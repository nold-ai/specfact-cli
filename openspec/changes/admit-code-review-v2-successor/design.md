## Identity and verification

Use the existing official inventory record shape. The new record binds the archive SHA-256, the installed-tree SHA-256, and the full signed Modules commit. The official catalog and installer resolve this record through the existing canonical candidate path.

Verify the archive and signature independently before changing the inventory. Check the same signed payload against the revoked key and require explicit revocation. Verify that an altered archive leaves the current installation intact. Install the exact historical versions again and compare their restored trees with the original trees.
