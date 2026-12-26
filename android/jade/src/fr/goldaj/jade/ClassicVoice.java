package fr.goldaj.jade;

import static fr.goldaj.jade.Ui.data;

import android.media.*;
import android.os.SystemClock;
import android.util.Base64;

import okhttp3.Response;

import okio.BufferedSource;

import org.json.*;

import java.io.*;
import java.nio.*;

/** PCM on the device, with the original authenticated NDJSON conversation contract. */
final class ClassicVoice {
    private final JadeSession host;
    private volatile int generation;
    private volatile int silenced = -1;
    private volatile boolean recording, active, keep;

    ClassicVoice(JadeSession s) {
        host = s;
    }

    boolean active() {
        return active;
    }

    boolean recording() {
        return recording;
    }

    boolean start() {
        if (active) return false;
        int n = ++generation;
        active = recording = keep = true;
        host.render();
        JadeApi.IO.execute(() -> record(n));
        return true;
    }

    void finish(boolean send) {
        if (recording) {
            keep = send;
            recording = false;
        }
    }

    // A quick switch to another app stops capture and playback, but a message
    // already submitted still owns its turn and can receive its written reply.
    void pause() {
        if (recording) cancel();
        else silence();
    }

    void silence() {
        silenced = generation;
        host.scene.cancelPerformance();
        host.scene.mouth(0);
    }

    void cancel() {
        generation++;
        active = recording = keep = false;
        host.scene.cancelPerformance();
        host.scene.mouth(0);
        host.finishChat("", "");
    }

    static byte[] wav(byte[] pcm, int size) {
        ByteBuffer b = ByteBuffer.allocate(44 + size).order(ByteOrder.LITTLE_ENDIAN);
        b.putInt(0x46464952).putInt(36 + size).putInt(0x45564157).putInt(0x20746d66);
        b.putInt(16).putShort((short) 1).putShort((short) 1).putInt(16000).putInt(32000);
        b.putShort((short) 2)
                .putShort((short) 16)
                .putInt(0x61746164)
                .putInt(size)
                .put(pcm, 0, size);
        return b.array();
    }

    private void record(int n) {
        AudioRecord mic = null;
        byte[] raw = new byte[640000];
        int pos = 0;
        boolean failed = false;
        try {
            int min =
                    AudioRecord.getMinBufferSize(
                            16000, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT);
            mic =
                    new AudioRecord(
                            MediaRecorder.AudioSource.VOICE_RECOGNITION,
                            16000,
                            AudioFormat.CHANNEL_IN_MONO,
                            AudioFormat.ENCODING_PCM_16BIT,
                            Math.max(8192, min * 2));
            if (n != generation) return;
            mic.startRecording();
            while (recording && n == generation && pos < raw.length) {
                int got = mic.read(raw, pos, Math.min(1280, raw.length - pos));
                if (got <= 0) throw new IOException();
                pos += got;
            }
        } catch (Exception e) {
            failed = true;
        } finally {
            if (mic != null) mic.release();
        }
        boolean error = failed;
        byte[] audio = pos >= 3200 && !failed ? wav(raw, pos) : null;
        host.ui.post(
                () -> {
                    if (n != generation || host.closed) return;
                    recording = active = false;
                    if (keep && audio != null) host.sendChat("", audio);
                    else {
                        host.render();
                        if (error) host.a.notice("Micro indisponible sur ce téléphone.");
                        else if (keep) host.a.notice("Maintiens le micro pendant que tu parles.");
                    }
                });
    }

    void turn(String text, byte[] wav, boolean sound) {
        int n = ++generation;
        String thread = host.api.thread;
        JSONObject body =
                wav == null ? data("text", text, "session", thread, "speak", sound) : null;
        active = true;
        JadeApi.IO.execute(
                () -> {
                    String ref = "", issue = "";
                    boolean done = false, answered = false;
                    Speaker speaker = new Speaker(n);
                    try (Response response =
                            host.api.call(
                                    wav == null ? "/api/chat" : "/api/voice",
                                    body,
                                    wav,
                                    true,
                                    sound,
                                    thread)) {
                        BufferedSource source = response.body().source();
                        while (n == generation && !source.exhausted()) {
                            JSONObject item = new JSONObject(source.readUtf8LineStrict(10500000));
                            String type = item.optString("type");
                            if (type.equals("reply") && !answered) {
                                ref = item.optString("turn_ref");
                                answered = true;
                                host.ui.post(
                                        () -> {
                                            if (n != generation) return;
                                            if (!item.isNull("transcript"))
                                                host.line("me", item.optString("transcript"), null);
                                            host.scene.express(item.optString("intent", "neutral"));
                                            host.scene.perform(
                                                    item.optJSONObject("gesture"),
                                                    sound && n != silenced);
                                            host.line(
                                                    "jade",
                                                    item.optString("reply"),
                                                    item.optJSONArray("attachments"));
                                            host.api.receipt(
                                                    item.optString("turn_ref"),
                                                    "text_received",
                                                    thread);
                                        });
                            } else if (type.equals("pcm") && sound) {
                                speaker.feed(
                                        Base64.decode(item.getString("pcm_b64"), Base64.DEFAULT),
                                        item.getInt("sample_rate"),
                                        0);
                            } else if (type.equals("wav") && sound) {
                                speaker.wave(
                                        Base64.decode(
                                                item.getString("audio_wav_b64"), Base64.DEFAULT));
                            } else if (type.equals("audio_error"))
                                issue = "La réponse est affichée, mais la voix est indisponible.";
                            else if (type.equals("done")) {
                                done = true;
                                break;
                            }
                        }
                        if (speaker.drain() && done && issue.isEmpty() && n == generation)
                            host.api.receipt(ref, "audio_ended", thread);
                        if (!done) issue = "Réponse interrompue en cours de transmission.";
                    } catch (Exception failure) {
                        issue =
                                answered
                                        ? "Réponse reçue. Lecture audio interrompue."
                                        : JadeApi.message(failure);
                    } finally {
                        speaker.close();
                    }
                    String error = issue, retry = answered ? "" : text;
                    host.ui.post(
                            () -> {
                                if (n != generation || host.closed) return;
                                active = false;
                                host.scene.avatar.voice(false);
                                host.scene.mouth(0);
                                host.finishChat(error, retry);
                            });
                });
    }

    static float energy(byte[] pcm, int start, int length) {
        double squares = 0;
        for (int i = start; i < start + length - 1; i += 2) {
            int v = (pcm[i] & 255) | (pcm[i + 1] << 8);
            squares += (double) v * v;
        }
        return (float) Math.sqrt(squares / Math.max(1, length / 2));
    }

    final class Speaker {
        final int request;
        AudioTrack track;
        int rate, frames;

        Speaker(int request) {
            this.request = request;
        }

        void wave(byte[] pcm) throws IOException {
            if (pcm.length < 44) throw new IOException();
            ByteBuffer file = ByteBuffer.wrap(pcm).order(ByteOrder.LITTLE_ENDIAN);
            int hz = file.getInt(24);
            for (int p = 12; p <= pcm.length - 8; ) {
                int size = file.getInt(p + 4);
                if (file.getInt(p) == 0x61746164) {
                    feed(pcm, hz, p + 8);
                    return;
                }
                if (size < 0 || size > pcm.length - p - 8) break;
                p += 8 + size + size % 2;
            }
            throw new IOException();
        }

        boolean audible() {
            return generation == request && silenced != request;
        }

        void feed(byte[] pcm, int hz, int offset) throws IOException {
            if (!audible()) return;
            if (hz < 8000 || hz > 48000) throw new IOException();
            if (track == null) {
                rate = hz;
                int min =
                        AudioTrack.getMinBufferSize(
                                hz, AudioFormat.CHANNEL_OUT_MONO, AudioFormat.ENCODING_PCM_16BIT);
                track =
                        new AudioTrack.Builder()
                                .setAudioAttributes(
                                        new AudioAttributes.Builder()
                                                .setUsage(AudioAttributes.USAGE_MEDIA)
                                                .setContentType(AudioAttributes.CONTENT_TYPE_SPEECH)
                                                .build())
                                .setAudioFormat(
                                        new AudioFormat.Builder()
                                                .setSampleRate(hz)
                                                .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                                                .setChannelMask(AudioFormat.CHANNEL_OUT_MONO)
                                                .build())
                                .setBufferSizeInBytes(Math.max(min, hz / 5))
                                .setTransferMode(AudioTrack.MODE_STREAM)
                                .build();
                track.play();
            }
            int gain = 100 + host.boost() * 2;
            if (gain > 100)
                for (int i = offset; i < pcm.length - 1; i += 2) {
                    int sample = ((pcm[i] & 255) | (pcm[i + 1] << 8)) * gain / 100;
                    sample = Math.max(-32768, Math.min(32767, sample));
                    pcm[i] = (byte) sample;
                    pcm[i + 1] = (byte) (sample >> 8);
                }
            for (int p = offset; p < pcm.length - 1 && audible(); ) {
                int size = Math.min(hz / 15 * 2, pcm.length - p);
                int written = track.write(pcm, p, size, AudioTrack.WRITE_BLOCKING);
                if (written <= 0) throw new IOException();
                frames += written / 2;
                float amp = energy(pcm, p, written);
                host.ui.post(
                        () -> {
                            if (audible()) {
                                host.keepCaption();
                                host.scene.avatar.voice(true);
                                host.scene.mouth(amp / 3800);
                            }
                        });
                p += written;
            }
        }

        boolean drain() {
            if (track == null) return false;
            long deadline = SystemClock.elapsedRealtime() + 2500;
            while (audible() && track.getPlaybackHeadPosition() < frames) {
                if (SystemClock.elapsedRealtime() > deadline) return false;
                SystemClock.sleep(15);
            }
            return audible();
        }

        void close() {
            if (track != null) track.release();
        }
    }
}
