// MIT License — Copyright (c) 2026 Pau Colomé
// Minimal single-file Java 21 wrapper around OWL2VOWL packaged in tools/widoco.jar.
// Usage: java -cp tools/widoco.jar scripts/ExportVowl.java <input-ontology.ttl> <output.json>

import it.gov.innovazione.owl2vowl.Owl2Vowl;
import java.io.FileInputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

public class ExportVowl {
    public static void main(String[] args) throws Exception {
        if (args.length != 2) {
            System.err.println("Usage: ExportVowl <input-ontology.ttl> <output.json>");
            System.exit(1);
        }
        Path output = Path.of(args[1]);
        if (output.getParent() != null) {
            Files.createDirectories(output.getParent());
        }
        try (FileInputStream in = new FileInputStream(args[0])) {
            Owl2Vowl converter = new Owl2Vowl(in);
            Files.writeString(output, converter.getJsonAsString(), StandardCharsets.UTF_8);
        }
    }
}
