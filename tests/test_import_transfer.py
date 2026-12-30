"""Bounds and expiry for authenticated staged recipe transfers."""
import importlib.util
import unittest
from pathlib import Path

spec=importlib.util.spec_from_file_location("transfer",Path(__file__).parents[1]/"custom_components/essensplanung/import_transfer.py")
mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)

class TransferTests(unittest.TestCase):
    def test_bounds_and_expiry(self):
        now=[0.0]
        transfer=mod.ImportTransfers(lambda:now[0])
        week="2026-12-28"
        for size in (0,-1,True,mod.MAX_TRANSFER_BYTES+1):
            with self.assertRaises(ValueError):transfer.begin("owner",week,size)
        tokens=[transfer.begin("owner",week,mod.MAX_TRANSFER_BYTES)["token"] for _ in range(mod.MAX_SESSIONS)]
        with self.assertRaises(ValueError):transfer.begin("other",week,1)
        with self.assertRaises(ValueError):transfer.append("owner",week,tokens[0],0,"x"*(mod.MAX_CHUNK_BYTES+1))
        with self.assertRaises(ValueError):transfer.append("owner","2027-01-04",tokens[0],0,"x")
        now[0]+=mod.TRANSFER_TTL+1
        with self.assertRaises(ValueError):transfer.finish("owner",week,tokens[0])
        token=transfer.begin("owner",week,4)["token"]
        self.assertEqual(transfer.append("owner",week,token,0,"😀")["received"],4)
        self.assertEqual(transfer.finish("owner",week,token),["😀"])

    def test_cancel_is_owner_bound(self):
        transfer=mod.ImportTransfers()
        week="2026-12-28"
        token=transfer.begin("owner",week,3)["token"]
        transfer.cancel("other",week,token)
        transfer.append("owner",week,token,0,"ABC")
        self.assertEqual(transfer.finish("owner",week,token),["ABC"])
