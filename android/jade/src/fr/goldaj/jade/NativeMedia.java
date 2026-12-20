package fr.goldaj.jade;

import android.content.Context;
import android.media.AudioDeviceInfo;
import android.media.AudioManager;
import android.media.MediaRecorder;
import android.os.Build;
import android.os.SystemClock;

import org.webrtc.*;
import org.webrtc.audio.JavaAudioDeviceModule;

import java.util.Collections;
import java.util.concurrent.*;

/**
 * One audio device, one generation of the WebRTC connection. All calls to dispose run off both the
 * UI and the WebRTC observer threads.
 */
final class NativeMedia implements PeerConnection.Observer {
    private static final ExecutorService RTC = Executors.newSingleThreadExecutor();
    private static boolean initialized;
    private final NativeLive live;
    private final Context app;
    private final AudioManager manager;
    final LiveBuffer input;
    private JavaAudioDeviceModule module;
    private PeerConnectionFactory factory;
    private PeerConnection peer;
    private SessionDescription pendingOffer;
    private DataChannel events;
    private AudioSource source;
    private AudioTrack mic, speaker;
    private boolean routing, previousSpeaker, switchSpeaker;
    private int previousMode;
    private volatile boolean closed;
    private volatile Thread recordingThread, playbackThread;
    private volatile int gain;
    private long lastFrame;
    volatile long lastInput, lastSound;

    NativeMedia(NativeLive live) {
        this.live = live;
        app = live.host.a.getApplicationContext();
        manager = app.getSystemService(AudioManager.class);
        gain = live.host.boost();
        input =
                new LiveBuffer(
                        () -> post(() -> live.wake(this)),
                        () -> post(live::pulse),
                        () ->
                                error(
                                        "Le réseau est trop lent pour envoyer la première phrase."
                                            + " Réessaie."));
    }

    private void post(Runnable work) {
        live.host.ui.post(
                () -> {
                    if (!closed && live.media == this) work.run();
                });
    }

    private void error(String msg) {
        post(() -> live.fail(msg));
    }

    private void run(Runnable task) {
        RTC.execute(
                () -> {
                    if (closed) return;
                    try {
                        task.run();
                    } catch (RuntimeException | LinkageError failure) {
                        android.util.Log.w(
                                "JadeMedia",
                                "Audio indisponible (" + failure.getClass().getSimpleName() + ")");
                        error(
                                "La liaison audio Live n’a pas pu démarrer. Vérifie le micro et"
                                    + " réessaie.");
                    }
                });
    }

    @SuppressWarnings("deprecation")
    private void audioRoute() {
        previousMode = manager.getMode();
        previousSpeaker = manager.isSpeakerphoneOn();
        manager.setMode(AudioManager.MODE_IN_COMMUNICATION);
        routing = true;
        if (Build.VERSION.SDK_INT >= 31) {
            AudioDeviceInfo current = manager.getCommunicationDevice();
            if (current != null && current.getType() != AudioDeviceInfo.TYPE_BUILTIN_EARPIECE)
                return;
            for (AudioDeviceInfo d : manager.getAvailableCommunicationDevices()) {
                if (d.getType() == AudioDeviceInfo.TYPE_BUILTIN_SPEAKER)
                    switchSpeaker = manager.setCommunicationDevice(d);
            }
        } else if (!manager.isBluetoothScoOn() && !manager.isWiredHeadsetOn() && !previousSpeaker) {
            manager.setSpeakerphoneOn(true);
            switchSpeaker = true;
        }
    }

    @SuppressWarnings("deprecation")
    private void releaseRoute() {
        if (!routing) return;
        if (switchSpeaker) {
            if (Build.VERSION.SDK_INT >= 31) manager.clearCommunicationDevice();
            else manager.setSpeakerphoneOn(previousSpeaker);
        }
        manager.setMode(previousMode);
    }

    void arm() {
        run(
                () -> {
                    if (!initialized) {
                        PeerConnectionFactory.initialize(
                                PeerConnectionFactory.InitializationOptions.builder(app)
                                        .setEnableInternalTracer(false)
                                        .createInitializationOptions());
                        initialized = true;
                    }
                    audioRoute();
                    module =
                            JavaAudioDeviceModule.builder(app)
                                    .setInputSampleRate(48000)
                                    .setAudioSource(MediaRecorder.AudioSource.VOICE_COMMUNICATION)
                                    .setAudioRecordStateCallback(
                                            new JavaAudioDeviceModule.AudioRecordStateCallback() {
                                                public void onWebRtcAudioRecordStart() {
                                                    recordingThread = Thread.currentThread();
                                                }

                                                public void onWebRtcAudioRecordStop() {}
                                            })
                                    .setAudioTrackStateCallback(
                                            new JavaAudioDeviceModule.AudioTrackStateCallback() {
                                                public void onWebRtcAudioTrackStart() {
                                                    playbackThread = Thread.currentThread();
                                                }

                                                public void onWebRtcAudioTrackStop() {}
                                            })
                                    .setAudioTrackErrorCallback(
                                            new JavaAudioDeviceModule.AudioTrackErrorCallback() {
                                                public void onWebRtcAudioTrackInitError(
                                                        String msg) {
                                                    speakerError();
                                                }

                                                public void onWebRtcAudioTrackStartError(
                                                        JavaAudioDeviceModule
                                                                        .AudioTrackStartErrorCode
                                                                code,
                                                        String msg) {
                                                    speakerError();
                                                }

                                                public void onWebRtcAudioTrackError(String msg) {
                                                    speakerError();
                                                }
                                            })
                                    .setAudioRecordErrorCallback(
                                            new JavaAudioDeviceModule.AudioRecordErrorCallback() {
                                                public void onWebRtcAudioRecordInitError(
                                                        String msg) {
                                                    micError();
                                                }

                                                public void onWebRtcAudioRecordStartError(
                                                        JavaAudioDeviceModule
                                                                        .AudioRecordStartErrorCode
                                                                code,
                                                        String msg) {
                                                    micError();
                                                }

                                                public void onWebRtcAudioRecordError(String msg) {
                                                    micError();
                                                }
                                            })
                                    .setAudioBufferCallback(
                                            (buf, format, channels, rate, size, ns) -> {
                                                lastInput = SystemClock.elapsedRealtime();
                                                input.input(buf);
                                                return ns;
                                            })
                                    .setPlaybackSamplesReadyCallback(
                                            samples -> {
                                                long now = SystemClock.elapsedRealtime();
                                                byte[] pcm = samples.getData();
                                                float amplitude =
                                                        ClassicVoice.energy(pcm, 0, pcm.length);
                                                if (amplitude > 195) lastSound = now;
                                                if (now - lastFrame >= 35) {
                                                    lastFrame = now;
                                                    post(
                                                            () ->
                                                                    live.playback(
                                                                            this,
                                                                            Math.min(
                                                                                    1,
                                                                                    amplitude
                                                                                            / 4350f)));
                                                }
                                            })
                                    .createAudioDeviceModule();
                    factory =
                            PeerConnectionFactory.builder()
                                    .setAudioDeviceModule(module)
                                    .createPeerConnectionFactory();
                    // The ADM starts one local recorder before a peer exists and later
                    // hands that same recorder to the connection without a capture gap.
                    lastInput = SystemClock.elapsedRealtime();
                    if (!module.requestStartRecording()) micError();
                });
    }

    private void speakerError() {
        error("Android n’a pas pu lire la voix de Jade. Vérifie la sortie audio.");
    }

    private void micError() {
        error("Android n’a pas pu ouvrir le micro. Vérifie son accès dans Android.");
    }

    void offer() {
        run(
                () -> {
                    PeerConnection.RTCConfiguration config =
                            new PeerConnection.RTCConfiguration(Collections.emptyList());
                    config.sdpSemantics = PeerConnection.SdpSemantics.UNIFIED_PLAN;
                    peer = factory.createPeerConnection(config, this);
                    if (peer == null) {
                        error("Impossible de préparer la conversation Live.");
                        return;
                    }
                    source = factory.createAudioSource(new MediaConstraints());
                    mic = factory.createAudioTrack("jade-mic", source);
                    peer.addTrack(mic, Collections.singletonList("jade"));
                    // The PC supervises the session. No provider commands originate on the phone.
                    events = peer.createDataChannel("oai-events", new DataChannel.Init());
                    peer.createOffer(
                            new Sdp() {
                                public void onCreateSuccess(SessionDescription local) {
                                    // Do not start a native sender until the PC accepts. A
                                    // declined offer should only have a local recorder to stop.
                                    run(
                                            () -> {
                                                pendingOffer = local;
                                                post(
                                                        () ->
                                                                live.offer(
                                                                        NativeMedia.this,
                                                                        local.description));
                                            });
                                }
                            },
                            new MediaConstraints());
                });
    }

    void answer(String sdp) {
        run(
                () ->
                        peer.setLocalDescription(
                                new Sdp() {
                                    public void onSetSuccess() {
                                        run(
                                                () ->
                                                        peer.setRemoteDescription(
                                                                new Sdp() {},
                                                                new SessionDescription(
                                                                        SessionDescription.Type
                                                                                .ANSWER,
                                                                        sdp)));
                                    }
                                },
                                pendingOffer));
    }

    private abstract class Sdp implements SdpObserver {
        public void onCreateSuccess(SessionDescription ignored) {}

        public void onSetSuccess() {}

        public void onCreateFailure(String reason) {
            error("Offre audio Live indisponible.");
        }

        public void onSetFailure(String reason) {
            error("La négociation audio Live a échoué.");
        }
    }

    private void gain() {
        if (speaker != null) speaker.setVolume(1.0 + gain * .02);
    }

    void volume(int value) {
        gain = value;
        run(this::gain);
    }

    void mute() {
        input.muted = true;
        run(
                () -> {
                    // Disable the manual pre-roll *before* disabling the sender.
                    // Otherwise a final 10 ms callback can outlive the native buffer.
                    if (module != null) {
                        module.setMicrophoneMute(true);
                        module.requestStopRecording();
                    }
                    if (mic != null) mic.setEnabled(false);
                });
    }

    void close() {
        if (closed) return;
        closed = true;
        input.muted = true;
        RTC.execute(
                () -> {
                    // Relinquish our pre-roll first. WebRTC can now stop the recorder
                    // when it tears down its own sender, including on an aborted offer.
                    if (module != null) {
                        module.setMicrophoneMute(true);
                        module.requestStopRecording();
                    }
                    if (mic != null) mic.setEnabled(false);
                    if (events != null) events.dispose();
                    if (peer != null) peer.dispose();
                    if (mic != null) mic.dispose();
                    if (source != null) source.dispose();
                    // WebRTC's internal join gives up after 2 seconds. A slow audio
                    // driver can still be inside a JNI call at that point. Keep the
                    // native device alive until both callbacks have actually returned.
                    if (factory != null) factory.dispose();
                    awaitExit(recordingThread);
                    awaitExit(playbackThread);
                    if (module != null) module.release();
                    input.clear();
                    releaseRoute();
                });
    }

    private static void awaitExit(Thread audio) {
        if (audio == null || audio == Thread.currentThread()) return;
        try {
            audio.join(2500L);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
        if (audio.isAlive()) android.util.Log.w("JadeMedia", "Attente prolongée du pilote audio");
    }

    @Override
    public void onConnectionChange(PeerConnection.PeerConnectionState state) {
        if (state == PeerConnection.PeerConnectionState.CONNECTED) {
            input.connected = true;
            post(() -> live.connected(this));
        }
        if (state == PeerConnection.PeerConnectionState.FAILED
                || state == PeerConnection.PeerConnectionState.CLOSED) post(() -> live.lost(this));
    }

    @Override
    public void onTrack(RtpTransceiver transceiver) {
        MediaStreamTrack track = transceiver.getReceiver().track();
        if (track instanceof AudioTrack)
            run(
                    () -> {
                        speaker = (AudioTrack) track;
                        gain();
                    });
    }

    public void onSignalingChange(PeerConnection.SignalingState state) {}

    public void onIceConnectionChange(PeerConnection.IceConnectionState state) {}

    public void onIceConnectionReceivingChange(boolean receiving) {}

    public void onIceGatheringChange(PeerConnection.IceGatheringState state) {}

    public void onIceCandidate(IceCandidate candidate) {}

    public void onIceCandidatesRemoved(IceCandidate[] candidates) {}

    public void onAddStream(MediaStream stream) {}

    public void onRemoveStream(MediaStream stream) {}

    public void onDataChannel(DataChannel data) {}

    public void onRenegotiationNeeded() {}
}
