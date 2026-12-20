package fr.goldaj.jade;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;

public final class UpdatePackageTest {
    private static final String ABC =
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad";
    private static final String TAG = "\"" + ABC + "\"";
    private static final UpdatePackage OFFER = UpdatePackage.from("2.10.0", ABC);

    static void check(boolean value, String reason) {
        if (!value) throw new AssertionError(reason);
    }

    private static void invalid(int status, long length, long offset, String range, String tag)
            throws IOException {
        try {
            OFFER.total(status, length, offset, range, tag);
            throw new AssertionError("incorrect HTTP range accepted");
        } catch (IOException expected) {
            // Expected refusal.
        }
    }

    public static void main(String[] args) throws Exception {
        check(OFFER.newer("2.9.9") && OFFER.newer("1.11.22"), "numeric order");
        check(!OFFER.newer("2.10.0") && !OFFER.newer("3.0.0") && !OFFER.newer(null), "no rollback");
        for (String value :
                new String[] {null, "", "2.0.", "x.y.z", "2.1.-1", "99999999999.0.1", "../4.5.0"})
            check(UpdatePackage.from(value, ABC) == null, "version format");
        for (String value :
                new String[] {
                    null, "", "../" + ABC, ABC.toUpperCase(java.util.Locale.ROOT), ABC.substring(1)
                }) check(UpdatePackage.from("2.1.0", value) == null, "content address format");
        byte[] sig = {1, 2}, other = {1, 3};
        check(
                OFFER.accepts("jade", 1, sig, "jade", "2.10.0", 2, sig.clone()),
                "matching signed upgrade");
        check(!OFFER.accepts("jade", 1, sig, "jade", "2.10.0", 2, other), "wrong signer");
        check(!OFFER.accepts("jade", 1, sig, "jade", "2.10.0", 2, null), "missing signer");
        check(!OFFER.accepts("jade", 1, null, "jade", "2.10.0", 2, null), "both signers missing");
        check(!OFFER.accepts("jade", 1, sig, "other", "2.10.0", 2, sig), "package mismatch");
        check(!OFFER.accepts("jade", 1, sig, "jade", "2.11.0", 2, sig), "unexpected version");
        check(!OFFER.accepts("jade", 1, sig, "jade", "2.10.0", 1, sig), "same build");
        check(!OFFER.accepts("jade", 2, sig, "jade", "2.10.0", 1, sig), "older build");
        check(OFFER.total(200, 24, 0, null, TAG) == 24, "fresh transfer");
        check(OFFER.total(200, 24, 3, null, TAG) == 24, "replace partial on 200");
        check(OFFER.total(206, 21, 3, "bytes 3-23/24", TAG) == 24, "resume exact file");
        invalid(206, 21, 3, "bytes 5-23/24", TAG);
        invalid(206, 21, 3, "bytes 3-23/25", TAG);
        invalid(206, 21, 3, "bytes 3-23/24", "other");
        invalid(206, 21, 0, "bytes 0-20/21", TAG);
        invalid(206, UpdatePackage.LIMIT, 1, null, TAG);
        invalid(200, UpdatePackage.LIMIT + 1, 0, null, TAG);
        invalid(200, 0, 0, null, TAG);
        invalid(302, 22, 0, null, TAG);
        File tmp = File.createTempFile("jade-download-", ".bin");
        try {
            check(!OFFER.matches(tmp), "empty");
            Files.write(tmp.toPath(), "abc".getBytes(StandardCharsets.US_ASCII));
            check(OFFER.matches(tmp), "valid SHA-256");
            Files.write(tmp.toPath(), "abd".getBytes(StandardCharsets.US_ASCII));
            check(!OFFER.matches(tmp), "corruption");
        } finally {
            Files.deleteIfExists(tmp.toPath());
        }
        System.out.println("Jade version, package, signer, HTTP resumption and digest OK");
    }
}
