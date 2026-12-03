# SPDX-License-Identifier: Apache-2.0
"""Pins the kernel layout rules the build depends on (kernel/structure.html, tools/kernel-layout)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "kernel-layout"))
from gen import map_file


def target(path):
    return map_file(path, set(), set())


class KernelLayoutRules(unittest.TestCase):
    def test_files_the_user_side_build_reads_are_kept(self):
        # build/kernel/build_efile.sh, emitter/mmp.py (<mmp dir>/../eabi), genexec.sh
        self.assertEqual(
            target("kernel/eka/kernel/arm/byte_pair.cia")[:2],
            ("move", "services/files/loader/classic/arch/arm32/byte_pair.cia"),
        )
        self.assertEqual(
            target("kernel/eka/eabi/euseru.def")[:2],
            ("move", "runtime/classic/eabi/euseru.def"),
        )
        self.assertEqual(
            target("kernel/eka/kernel/execs.txt")[:2], ("move", "abi/exec/execs.txt")
        )

    def test_old_ports_are_dropped(self):
        self.assertEqual(target("kernel/eka/kernel/x86/ncsched.cpp")[0], "drop")

    def test_debug_code_is_fenced(self):
        status, path, _ = target("baseport/arm64/common/specific/a64_dbgmon.cpp")
        self.assertEqual(status, "own")
        self.assertTrue(path.startswith("debug/"))


if __name__ == "__main__":
    unittest.main()
