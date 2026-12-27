import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import psp_font_es  # noqa: E402


class FontPatchTests(unittest.TestCase):
    def synthetic_font(self, entries=64):
        buf = bytearray(entries * psp_font_es.ENTRY_SIZE)
        for i in range(entries):
            struct.pack_into("<II", buf, i * psp_font_es.ENTRY_SIZE, 0x00000041 + i, 0x00008140 + i)
        for i in psp_font_es.ES_GLYPHS:
            struct.pack_into("<II", buf, i * psp_font_es.ENTRY_SIZE, psp_font_es.EMPTY, psp_font_es.EMPTY)
        return bytes(buf)

    def test_glyphs_cover_required_spanish_characters(self):
        chars = "".join(psp_font_es.ES_GLYPHS.values())
        for needed in "áéíóúüñ¿¡ÁÉÍÓÚÜÑ":
            self.assertIn(needed, chars)
        self.assertEqual(len(set(psp_font_es.ES_GLYPHS.values())), len(psp_font_es.ES_GLYPHS))
        self.assertEqual(len(psp_font_es.ES_GLYPHS), 18)

    def test_patch_font_fills_only_empty_slots(self):
        before = self.synthetic_font()
        after = psp_font_es.patch_font(before)
        self.assertEqual(len(after), len(before))
        for index, char in psp_font_es.ES_GLYPHS.items():
            off = index * psp_font_es.ENTRY_SIZE
            (uni,) = struct.unpack_from("<I", after, off)
            self.assertEqual(uni, ord(char))
            # untouched sjis field
            self.assertEqual(after[off + 4:off + 8], before[off + 4:off + 8])
        # every other entry is byte-identical
        for i in range(len(before) // psp_font_es.ENTRY_SIZE):
            if i in psp_font_es.ES_GLYPHS:
                continue
            chunk = slice(i * psp_font_es.ENTRY_SIZE, (i + 1) * psp_font_es.ENTRY_SIZE)
            self.assertEqual(after[chunk], before[chunk])
        self.assertEqual(psp_font_es.read_glyph_map(after), psp_font_es.ES_GLYPHS)

    def test_patch_font_is_idempotent(self):
        once = psp_font_es.patch_font(self.synthetic_font())
        twice = psp_font_es.patch_font(once)
        self.assertEqual(once, twice)

    def test_patch_font_refuses_to_overwrite_real_glyph(self):
        buf = bytearray(self.synthetic_font())
        struct.pack_into("<II", buf, 5 * psp_font_es.ENTRY_SIZE, 0x00000055, 0x00008100)
        with self.assertRaises(ValueError):
            psp_font_es.patch_font(bytes(buf))

    def test_patch_font_rejects_bad_size(self):
        with self.assertRaises(ValueError):
            psp_font_es.patch_font(b"abc")


class RecipeIntegrityTests(unittest.TestCase):
    """Cheap checks that the upstream recipes we rely on are present and well-formed."""

    def test_upstream_recipes_present(self):
        recipes = ROOT / "patcher" / "recipes"
        for name in ["scripts.json", "plain-text-recipe.json", "pc-inputs.json", "opcodes.json"]:
            self.assertTrue((recipes / name).is_file(), name)

    def test_license_files_present(self):
        self.assertTrue((ROOT / "LICENSE").is_file())
        self.assertTrue((ROOT / "translation" / "LICENSE").is_file())


if __name__ == "__main__":
    unittest.main()
