import unittest

from auditor.extractor_unidad import slug_texto
from auditor.normalizador_categorias import (
    _es_categoria_basura_o_ambigua,
    _motivo_incoherencia_categoria,
    construir_diccionarios_categorias,
)
from auditor.saneador_marcas import _es_marca_ruido_obvio


class NormalizationSafetyTests(unittest.TestCase):
    def test_slug_removes_accents_and_normalizes_spaces(self):
        self.assertEqual(slug_texto("  Categoría   General "), "categoria general")

    def test_garbage_subcategory_is_rejected_even_with_valid_category(self):
        self.assertTrue(_es_categoria_basura_o_ambigua("Almacén", "Varios"))
        self.assertTrue(_es_categoria_basura_o_ambigua("Bebidas", "General"))

    def test_specific_subcategory_is_not_rejected(self):
        self.assertFalse(_es_categoria_basura_o_ambigua("Bebidas", "Aguas saborizadas"))

    def test_generic_master_rules_are_not_loaded(self):
        exacto, fuzzy, arbol, ambiguos = construir_diccionarios_categorias(
            [
                {
                    "raw_cat1": "Bebidas",
                    "raw_cat2": "General",
                    "raw_cat3": "",
                    "norm_cat1": "Bebidas",
                    "norm_cat2": "General",
                },
                {
                    "raw_cat1": "Bebidas",
                    "raw_cat2": "Agua saborizada",
                    "raw_cat3": "",
                    "norm_cat1": "Bebidas",
                    "norm_cat2": "Aguas saborizadas",
                },
            ]
        )
        self.assertNotIn(("Bebidas", "General"), exacto.values())
        self.assertNotIn(("bebidas", "general"), fuzzy)
        self.assertIn(("Bebidas", "Agua saborizada"), exacto)
        self.assertEqual(arbol["Bebidas"], ["Aguas saborizadas"])
        self.assertEqual(ambiguos, set())

    def test_conflicting_raw_cat3_rules_are_not_collapsed_to_one_pair(self):
        exacto, fuzzy, _arbol, ambiguos = construir_diccionarios_categorias(
            [
                {
                    "raw_cat1": "Cuidado Personal",
                    "raw_cat2": "Cuidado Facial",
                    "raw_cat3": "Cremas",
                    "norm_cat1": "Perfumería y Cuidado Personal",
                    "norm_cat2": "Cuidado Facial",
                },
                {
                    "raw_cat1": "Cuidado Personal",
                    "raw_cat2": "Cuidado Facial",
                    "raw_cat3": "Bebidas",
                    "norm_cat1": "Bebidas",
                    "norm_cat2": "Bebidas Sin Alcohol",
                },
            ]
        )
        key = ("cuidado personal", "cuidado facial")
        self.assertIn(key, ambiguos)
        self.assertNotIn(("Cuidado Personal", "Cuidado Facial"), exacto)
        self.assertNotIn(key, fuzzy)

    def test_unambiguous_raw_cat3_rule_uses_normalized_subcategory(self):
        exacto, fuzzy, _arbol, ambiguos = construir_diccionarios_categorias(
            [
                {
                    "raw_cat1": "Cuidado Personal",
                    "raw_cat2": "Cuidado Facial",
                    "raw_cat3": "Cremas",
                    "norm_cat1": "Perfumería y Cuidado Personal",
                    "norm_cat2": "Dermocosmética",
                },
            ]
        )
        expected = ("Perfumería y Cuidado Personal", "Dermocosmética")
        self.assertEqual(exacto[("Cuidado Personal", "Cuidado Facial")], expected)
        self.assertEqual(fuzzy[("cuidado personal", "cuidado facial")], expected)
        self.assertEqual(ambiguos, set())

    def test_personal_care_origin_cannot_map_to_food_rubro(self):
        self.assertEqual(
            _motivo_incoherencia_categoria(
                "Cetaphil Hidratante Facial SPF 30 118ml",
                "Bebidas",
                "Bebidas Sin Alcohol",
                "Cuidado Personal",
                "Cuidado Facial",
            ),
            "cuidado_personal_en_rubro_alimentario",
        )

    def test_personal_care_without_category_origin_is_rejected_by_product_evidence(self):
        self.assertEqual(
            _motivo_incoherencia_categoria(
                "Shampoo Hidratante",
                "Almacén",
                "Cuidado Capilar",
            ),
            "cuidado_personal_en_rubro_alimentario",
        )

    def test_food_product_is_not_rejected_by_personal_care_guard(self):
        self.assertFalse(
            _motivo_incoherencia_categoria(
                "Crema de leche entera 200ml",
                "Almacén",
                "Lácteos",
                "Almacén",
                "Leches y Cremas",
            )
        )

    def test_aspiradora_is_rejected_from_kitchen_appliances(self):
        self.assertTrue(
            _motivo_incoherencia_categoria(
                "Aspiradora inalámbrica Daewoo Nimbus",
                "Electro y Tecnología",
                "Electrodomésticos de Cocina",
            )
        )

    def test_floor_mop_is_rejected_from_bathroom_cleaning(self):
        self.assertTrue(
            _motivo_incoherencia_categoria(
                "Trapo de piso Arlequin 46x58 cm",
                "Limpieza",
                "Limpieza de Baño",
            )
        )

    def test_semantic_guard_keeps_valid_products(self):
        self.assertFalse(
            _motivo_incoherencia_categoria(
                "Anafe eléctrico Alpaca",
                "Electro y Tecnología",
                "Electrodomésticos de Cocina",
            )
        )
        self.assertFalse(
            _motivo_incoherencia_categoria(
                "Balanza personal Daewoo",
                "Farmacia y Salud",
                "Cuidado Personal y Salud",
            )
        )

    def test_obvious_brand_noise_is_rejected(self):
        self.assertTrue(_es_marca_ruido_obvio("PROMOCIÓN"))
        self.assertTrue(_es_marca_ruido_obvio("Gaseosa"))

    def test_real_brand_candidate_is_not_rejected_as_obvious_noise(self):
        self.assertFalse(_es_marca_ruido_obvio("Arcor"))


if __name__ == "__main__":
    unittest.main()
