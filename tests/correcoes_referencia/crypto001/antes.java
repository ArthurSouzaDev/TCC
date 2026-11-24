package com.example.vulnapp.util;

import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Random;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;

public class SecurityUtils {

    // HASH001 (CWE-328): Use of Weak Hash
    public byte[] computeLegacyHash(String input) throws NoSuchAlgorithmException {
        MessageDigest md = MessageDigest.getInstance("MD5");
        return md.digest(input.getBytes());
    }

    // WEAKRAND001 (CWE-330): Use of Insufficiently Random Values
    public String generateRecoveryToken() {
        Random random = new Random();
        long value = random.nextLong();
        return Long.toHexString(value);
    }

    // CRYPTO001 (CWE-327): Use of a Broken or Risky Cryptographic Algorithm
    public byte[] encryptPayload(byte[] data) throws Exception {
        KeyGenerator keyGen = KeyGenerator.getInstance("DES");
        SecretKey key = keyGen.generateKey();
        Cipher cipher = Cipher.getInstance("DES/ECB/PKCS5Padding");
        cipher.init(Cipher.ENCRYPT_MODE, key);
        return cipher.doFinal(data);
    }
}

