import shutil
import tempfile
import unittest
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.order_summary import create_order, get_customer_dashboard


class TestCustomerDashboard(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.tmpdir.name) / "shop.db")
        shutil.copy(ROOT / "shop.db", self.db_path)

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_dashboard_fields_and_values(self):
        res = get_customer_dashboard(1, db_path=self.db_path)
        self.assertEqual(res["customer_id"], 1)
        self.assertEqual(res["customer_name"], "Customer 0001")
        self.assertGreater(res["total_orders"], 0)
        self.assertGreaterEqual(res["total_orders"], res["completed_orders"])
        self.assertGreater(res["total_spend_cents"], 0)
        self.assertEqual(len(res["recent_order_ids"]), 5)

    def test_dashboard_reflects_new_order(self):
        before = get_customer_dashboard(1, db_path=self.db_path)
        new_id = create_order(
            1,
            [{"category": "electronics", "quantity": 2, "unit_price_cents": 50000}],
            status="completed",
            db_path=self.db_path,
        )
        after = get_customer_dashboard(1, db_path=self.db_path)
        self.assertEqual(after["total_orders"], before["total_orders"] + 1)
        self.assertEqual(after["completed_orders"], before["completed_orders"] + 1)
        self.assertEqual(after["total_spend_cents"], before["total_spend_cents"] + 100000)
        self.assertEqual(after["recent_order_ids"][0], new_id)

    def test_missing_customer_raises(self):
        with self.assertRaises(ValueError):
            get_customer_dashboard(999999, db_path=self.db_path)


if __name__ == "__main__":
    unittest.main()
