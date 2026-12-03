# SPDX-License-Identifier: Apache-2.0
# Neo EPOC kernel layout v2: where every tracked file of NeoSymbian/kernel goes.
# Status: own = NeoSymbian code, moved file by file; move = inherited Symbian code the port builds, moved whole;
# merge = a byte-identical duplicate folded into one copy; unify = one of two different per-SoC copies, moved as a
# path-only change under platform/qcom/<soc>/drivers until a later commit unifies them; plan = kept for a named stage,
# not built yet; triage = tests and headers to qualify; plan and triage stay at their source path ("reserved") until
# their stage qualifies them; drop = deprecated, removed from the tree (kept by the tag pre-layout-v2, taken before
# NEK2b, and by symbian-201043_12 and upstream SymbianSource).
import re

# --- NeoSymbian files, one by one -------------------------------------------------------------------------------
B = "baseport/arm64/"
QCOM = {  # SoC block -> driver home, Linux-style (the path names the mainline driver a porter reads)
    "adsp": "drivers/remoteproc/qcom/adsp",
    "battery": "drivers/power/supply/pm660-fg",
    "bootctrl": "frameworks/boot/ab-slots",
    "cpufreq": "drivers/cpufreq/qcom",
    "dload": "drivers/soc/qcom/dload",
    "dsi": "drivers/display/msm/dsi",
    "dwc3": "drivers/usb/dwc3",
    "fat16": "frameworks/firmware/fat16",
    "geni_i2c": "drivers/i2c/busses/qcom-geni",
    "glink": "drivers/rpmsg/qcom-glink",
    "ipa": "drivers/net/ipa",
    "llcc": "drivers/soc/qcom/llcc",
    "mss": "drivers/remoteproc/qcom/mss",
    "pas": "drivers/remoteproc/qcom/pas",
    "qmp": "drivers/soc/qcom/aoss-qmp",
    "rpmh": "drivers/soc/qcom/rpmh",
    "rtc": "drivers/rtc/pm8xxx",
    "scm": "drivers/firmware/qcom-scm",
    "sdhci": "drivers/mmc/sdhci-msm",
    "smem": "drivers/soc/qcom/smem",
    "smmu": "drivers/iommu/arm-smmu",
    "smp2p": "drivers/soc/qcom/smp2p",
    "spmi": "drivers/spmi/pmic-arb",
    "telhal": "drivers/soc/qcom/telephony",
    "telmon": "debug/monitor/qcom",
    "tsens": "drivers/thermal/qcom/tsens",
    "ufs": "drivers/ufs/host/ufs-qcom",
    "ufshcd": "drivers/ufs/core",
    "ufs_phy": "drivers/phy/qcom/ufs",
    "usbpower": "drivers/phy/qcom/qusb2",
    "wcn3990": "drivers/net/wireless/ath/ath10k-snoc",
}
# headers only their own block includes stay beside the driver; every other qcom_*.h is a block's public API and goes
# to include/drivers/qcom (113 includes cross blocks today through -I $ASSPDIR)
QCOM_PRIVATE_H = {"qcom_battery.h", "qcom_tsens.h"}
QCOM_OWN_HOME_H = {
    "qcom_fat16.h",
    "ufshcd.h",
}  # a framework's or a generic core's header, beside its source

OWN = {
    # common/: split into the framework, driver or debug tool each file is
    B + "common/specific/a64_blk.cpp": (
        "frameworks/media/block/a64_blk.cpp",
        "the block-window core every storage driver plugs into",
    ),
    B + "common/inc/a64_blk.h": ("frameworks/media/block/a64_blk.h", ""),
    B + "common/specific/a64_medblk.cpp": (
        "frameworks/media/a64_medblk.cpp",
        "NEK1 extracts its read-only MBR classifier into frameworks/media/partition/",
    ),
    B + "common/specific/a64_media.cpp": ("frameworks/media/a64_media.cpp", ""),
    B + "common/specific/a64_medrofs.cpp": ("frameworks/media/a64_medrofs.cpp", ""),
    B + "common/specific/a64_medverity.cpp": (
        "frameworks/media/verity/a64_medverity.cpp",
        "FS5a block hashes",
    ),
    B + "common/inc/variantmediadef.h": ("frameworks/media/variantmediadef.h", ""),
    B + "common/specific/a64_devices.cpp": (
        "frameworks/device/a64_devices.cpp",
        "the driver model: probe, start, status, teardown (NEK2)",
    ),
    B + "common/inc/a64_device.h": ("frameworks/device/a64_device.h", ""),
    B + "common/specific/a64_ecomm.cpp": ("frameworks/comm/a64_ecomm.cpp", ""),
    B + "common/specific/a64_pipe.cpp": ("frameworks/pipe/a64_pipe.cpp", ""),
    B + "common/specific/a64_variant.cpp": (
        "boards/common/a64_variant.cpp",
        "HAL variant and extension start order",
    ),
    B + "common/specific/boot_common.cpp": (
        "tests/nanokernel/arm64/boot_common.cpp",
        "only build-kernel.sh (the nkernsa image) compiles it",
    ),
    B + "common/inc/a64_mutex.h": (
        "include/neo/a64_mutex.h",
        "NeoSymbian kernel helpers",
    ),
    B + "common/specific/a64_sha256.S": (
        "arch/arm64/crypto/a64_sha256.S",
        "ARMv8 SHA-2 instructions",
    ),
    B + "common/specific/a64_display.cpp": ("drivers/display/core/a64_display.cpp", ""),
    B + "common/specific/console_io.cpp": (
        "drivers/display/fbcon/console_io.cpp",
        "framebuffer console",
    ),
    B + "common/inc/a64_pl011_io.h": ("drivers/tty/serial/pl011/a64_pl011_io.h", ""),
    # USB device: the gadget core is a framework, functions sit under it, drivers/usb/dwc3 is the controller only
    B + "common/specific/a64_usb_acm_debug.cpp": (
        "frameworks/usb/functions/acm/acm_debug.cpp",
        "fshell's ACM port",
    ),
    B + "common/inc/a64_usb_dma.h": ("frameworks/usb/gadget/a64_usb_dma.h", ""),
    B + "common/inc/a64_usb_function.h": (
        "frameworks/usb/gadget/a64_usb_function.h",
        "the function interface DWC3 drives",
    ),
    B + "common/inc/a64_usb_link.h": ("frameworks/usb/gadget/a64_usb_link.h", ""),
    B + "common/inc/a64_usb_queue.h": ("frameworks/usb/gadget/a64_usb_queue.h", ""),
    B + "common/specific/a64_dbgmon.cpp": (
        "debug/monitor/a64_dbgmon.cpp",
        "development images only (KRN-002)",
    ),
    B + "common/inc/a64_dbgmon.h": (
        "debug/monitor/a64_dbgmon.h",
        "7 drivers include it today; include/neo/monitor.h replaces that",
    ),
    B + "common/specific/a64_usb_acm_monitor.cpp": (
        "debug/monitor/usb_acm_monitor.cpp",
        "",
    ),
    B + "common/estart.txt": (
        "boards/common/estart.txt",
        "drive setup every board starts from",
    ),
    B + "common/user/hal/config.hcf": ("boards/common/hal/config.hcf", ""),
    B + "common/user/hal/values.hda": ("boards/common/hal/values.hda", ""),
    B + "common/user/keymap/keymap.cpp": ("boards/common/keymap/keymap.cpp", ""),
    B + "README.md": ("boards/README.md", "how to add a device"),
    # QEMU virt
    B + "virt_assp/a64_pl011_comm.cpp": ("drivers/tty/serial/pl011/pl011_comm.cpp", ""),
    B + "virt_assp/a64_ramfb.cpp": ("drivers/display/ramfb/a64_ramfb.cpp", ""),
    B + "virt_assp/a64_serialkbd.cpp": (
        "drivers/input/serialkbd/a64_serialkbd.cpp",
        "",
    ),
    B + "virt_assp/virtio_blk.cpp": ("drivers/virtio/blk/virtio_blk.cpp", ""),
    B + "virt_assp/virtio_input.cpp": ("drivers/virtio/input/virtio_input.cpp", ""),
    # boards: configuration and policy only; their drivers move to drivers/
    B + "bonito_variant/variant.conf": (
        "boards/bonito/variant.conf",
        "board.toml replaces it as the last step of NEK2b",
    ),
    B + "bonito_variant/specific/pixel_bonito.cpp": ("boards/bonito/board.cpp", ""),
    B + "bonito_variant/specific/a64_audio.cpp": (
        "drivers/sound/cs35l36/a64_audio.cpp",
        "two CS35L36 amps + RT5514; bonito's routing moves to boards/bonito/board.toml",
    ),
    B + "bonito_variant/specific/a64_jack.cpp": (
        "drivers/sound/pm660l-codec/a64_jack.cpp",
        "",
    ),
    B + "bonito_variant/specific/a64_haptics.cpp": (
        "drivers/input/misc/drv2624/a64_haptics.cpp",
        "TI DRV2624",
    ),
    B + "bonito_variant/specific/a64_keys.cpp": (
        "drivers/input/keyboard/qcom-pmic-keys/pm660_keys.cpp",
        "one driver with fajita's",
    ),
    B + "bonito_variant/specific/a64_reboot.cpp": (
        "drivers/power/reset/qcom-pon/a64_reboot.cpp",
        "fajita already compiles this file from bonito's folder",
    ),
    B + "bonito_variant/specific/a64_touch.cpp": (
        "drivers/input/touchscreen/rmi4/rmi4.cpp",
        "Synaptics RMI4: one driver for bonito and fajita",
    ),
    B + "bonito_variant/specific/panel_sofef00.cpp": (
        "drivers/display/panel/samsung-sofef00.cpp",
        "",
    ),
    B + "sargo_variant/variant.conf": ("boards/sargo/variant.conf", ""),
    B + "sargo_variant/specific/pixel_sargo.cpp": ("boards/sargo/board.cpp", ""),
    B + "sargo_variant/specific/panel_s6e3fa7.cpp": (
        "drivers/display/panel/samsung-s6e3fa7.cpp",
        "",
    ),
    B + "fajita_variant/variant.conf": ("boards/fajita/variant.conf", ""),
    B + "fajita_variant/specific/oneplus_fajita.cpp": ("boards/fajita/board.cpp", ""),
    B + "fajita_variant/specific/panel_s6e3fc2x01.cpp": (
        "drivers/display/panel/samsung-s6e3fc2x01.cpp",
        "",
    ),
    B + "fajita_variant/specific/fajita_battery.cpp": (
        "drivers/power/supply/bq27xxx/fajita_battery.cpp",
        "TI bq27xxx fuel gauge",
    ),
    B + "fajita_variant/specific/fajita_charger.cpp": (
        "drivers/power/supply/pmi8998-charger/fajita_charger.cpp",
        "",
    ),
    B + "fajita_variant/specific/fajita_haptics.cpp": (
        "drivers/input/misc/qpnp-haptic/fajita_haptics.cpp",
        "PMI8998 LRA haptics",
    ),
    B + "fajita_variant/specific/fajita_keys.cpp": (
        "drivers/input/keyboard/qcom-pmic-keys/pm8998_keys.cpp",
        "one driver with bonito's",
    ),
    B + "fajita_variant/specific/fajita_touch.cpp": (
        "drivers/input/touchscreen/rmi4/rmi4_fajita.cpp",
        "merge into rmi4.cpp",
    ),
    B + "qemu_variant/variant.conf": ("boards/qemu/variant.conf", ""),
    B + "qemu_variant/specific/qemu_virt.cpp": ("boards/qemu/board.cpp", ""),
    # architecture
    "kernel/eka/kernel/arm64/boot.S": ("arch/arm64/boot/boot.S", ""),
    "kernel/eka/kernel/arm64/a64boot.cpp": (
        "arch/arm64/boot/a64boot.cpp",
        "MMU-off bootstrap, DTB RAM map",
    ),
    "kernel/eka/kernel/arm64/cinit.cpp": ("arch/arm64/boot/cinit.cpp", ""),
    "kernel/eka/kernel/arm64/ekern.lds": ("arch/arm64/boot/ekern.lds", ""),
    "kernel/eka/kernel/arm64/a64e_entry.cpp": ("arch/arm64/cpu/a64e_entry.cpp", ""),
    "kernel/eka/kernel/arm64/a64e_exc.cpp": ("arch/arm64/cpu/a64e_exc.cpp", ""),
    "kernel/eka/kernel/arm64/a64e_trap.S": ("arch/arm64/cpu/a64e_trap.S", ""),
    "kernel/eka/kernel/arm64/a64e_cache.cpp": ("arch/arm64/cpu/a64e_cache.cpp", ""),
    "kernel/eka/kernel/arm64/a64e_exec.cpp": (
        "arch/arm64/syscall/classic/a64e_exec.cpp",
        "the Classic decoder; NEK5 adds syscall/native beside it",
    ),
    "kernel/eka/kernel/arm64/a64e_a32fix.cpp": (
        "arch/arm64/compat32/a64e_a32fix.cpp",
        "SWP and LDRD fix-ups for old apps",
    ),
    "kernel/eka/nkernsmp/arm64/vectors.S": ("arch/arm64/cpu/vectors.S", ""),
    "kernel/eka/nkernsmp/arm64/a64_ctxsw.S": ("arch/arm64/cpu/a64_ctxsw.S", ""),
    "kernel/eka/nkernsmp/arm64/a64e_nkern.cpp": ("arch/arm64/cpu/a64e_nkern.cpp", ""),
    "kernel/eka/nkernsmp/arm64/a64s_ncsched.cpp": (
        "arch/arm64/cpu/a64s_ncsched.cpp",
        "",
    ),
    "kernel/eka/nkernsmp/arm64/a64s_ncutils.cpp": (
        "arch/arm64/cpu/a64s_ncutils.cpp",
        "",
    ),
    "kernel/eka/nkernsmp/arm64/a64s_rwspin.cpp": ("arch/arm64/cpu/a64s_rwspin.cpp", ""),
    "kernel/eka/nkernsmp/arm64/a64_platform.cpp": (
        "arch/arm64/cpu/a64_platform.cpp",
        "CPU admission and topology",
    ),
    "kernel/eka/common/arm64/a64s_atomics.cpp": ("arch/arm64/cpu/a64s_atomics.cpp", ""),
    "kernel/eka/nkernsmp/arm64/gicv3.cpp": ("drivers/irqchip/gicv3/gicv3.cpp", ""),
    "kernel/eka/memmodel/epoc/flexible/arm64/a64e_mmu.cpp": (
        "arch/arm64/mmu/a64e_mmu.cpp",
        "",
    ),
    "kernel/eka/memmodel/epoc/flexible/arm64/xinit.cpp": (
        "arch/arm64/mmu/xinit.cpp",
        "",
    ),
    "kernel/eka/memmodel/epoc/flexible/mmu/arm64/xmmu.cpp": (
        "arch/arm64/mmu/xmmu.cpp",
        "NEK3: 64-bit TPhysAddr, bank metadata",
    ),
    "kernel/eka/memmodel/epoc/flexible/mmu/arm64/xmmu.h": ("arch/arm64/mmu/xmmu.h", ""),
    # tests
    "kerneltest/e32test/arm64/a32test.S": (
        "tests/compat32/a32test.S",
        "the kernel-only image's [user] PASS program",
    ),
    "kerneltest/e32test/arm64/t_a64_serial.cpp": (
        "tests/kernel/arm64/t_a64_serial.cpp",
        "",
    ),
    "kerneltest/e32test/arm64/t_a64_serial.mmp": (
        "tests/kernel/arm64/t_a64_serial.mmp",
        "NEOCOM.EXE: build's components.py reads it",
    ),
    # NeoSymbian's GCC builds of the EABI run-time DLLs (Apache-2.0), read by legacy components.py
    "kernel/eka/compsupp/gcce/dfpaeabi.cpp": (
        "runtime/classic/compiler-support/gcce/dfpaeabi.cpp",
        "",
    ),
    "kernel/eka/compsupp/gcce/dfpaeabi.mmp": (
        "runtime/classic/compiler-support/gcce/dfpaeabi.mmp",
        "",
    ),
    "kernel/eka/compsupp/gcce/drtaeabi.cpp": (
        "runtime/classic/compiler-support/gcce/drtaeabi.cpp",
        "GCC drtaeabi.dll for old apps",
    ),
    "kernel/eka/compsupp/gcce/drtaeabi.mmp": (
        "runtime/classic/compiler-support/gcce/drtaeabi.mmp",
        "",
    ),
}
# arm64 headers keep their installed suffix (#include <nkernsmp/arm64/nk_plat.h>) under the arch's include root
for h in [
    "kernel/arm64/board.h",
    "memmodel/epoc/flexible/arm64/mmboot.h",
    "nkern/arm64/arm64_prelude.h",
    "nkern/arm64/port_prelude.h",
    "nkernsmp/arm64/a64_platform.h",
    "nkernsmp/arm64/a64_sysreg.h",
    "nkernsmp/arm64/ncern.h",
    "nkernsmp/arm64/nk_plat.h",
    "nkernsmp/arm64/gicv3.h",
]:
    OWN["kernel/eka/include/" + h] = ("arch/arm64/include/" + h, "")
OWN["kernel/eka/include/kernel/arm64/board.h"] = (
    "arch/arm64/include/kernel/arm64/board.h",
    "the board interface boards/*/board.cpp implement",
)
for f in ["a64_main_groups.cpp", "a64_main_select.cpp", "a64_nksa.cpp", "kernel.ld"]:
    OWN["kerneltest/e32test/nkernsa/arm64/" + f] = ("tests/nanokernel/arm64/" + f, "")
# one flat tools/ (v1); host tests in tools/tests/; test-*-qemu.py stay in tools/ (neo, e32-rs and browser CI call them)
HOST_TESTS = {
    "test-battery-host.py",
    "test-tsens-host.py",
    "test_fshell_link.py",
    "test_pl011_io.cpp",
    "test_usb_core.cpp",
    "test_usb_queue.cpp",
}
for f in [
    "build-ekern.sh",
    "build-kernel.sh",
    "build-userrom.sh",
    "census.sh",
    "ekern-census.sh",
    "fshell_link.py",
    "mkboot.py",
    "mkfont.py",
    "paths.sh",
    "phone.py",
    "rom_heap.tsv",
    "rombuild.py",
    "test-fshell-qemu.py",
    "test-serial-qemu.py",
    *HOST_TESTS,
]:
    OWN[B + "tools/" + f] = (("tools/tests/" if f in HOST_TESTS else "tools/") + f, "")


def own_qcom(path, identical, paired):
    """sdm670_assp / sdm845_assp files: one driver per block; an identical copy merges, a differing pair waits."""
    m = re.match(B + r"(sdm670|sdm845)_assp/(.+)$", path)
    if not m:
        return None
    soc, name = m.groups()
    if name == "README.md":
        return ("own", f"platform/qcom/{soc}/README.md", "")
    if name == "qcom_ipc.h":  # SoC data: the doorbell bits differ
        return ("own", f"platform/qcom/{soc}/qcom_ipc.h", "SoC data: doorbell bits")
    stem = re.sub(r"\.(cpp|h)$", "", name)
    home = QCOM.get(stem.removeprefix("qcom_"))
    if not home:
        return None
    if name.endswith(".h") and name not in QCOM_PRIVATE_H | QCOM_OWN_HOME_H:
        home = "include/drivers/qcom"
    if name in identical:
        if soc == "sdm845":
            return (
                "merge",
                f"{home}/{name}",
                "one source, compiled per SoC against platform/qcom/<soc>",
            )
        return (
            "own",
            f"{home}/{name}",
            "one source, compiled per SoC against platform/qcom/<soc>",
        )
    if name in paired:
        return (
            "unify",
            f"platform/qcom/{soc}/drivers/{name}",
            f"differs per SoC: unify into {home}/",
        )
    return ("own", f"{home}/{name}", "")


# --- inherited code, by prefix (first match wins) ----------------------------------------------------------------
DEAD = r"(^|/)(x86|win32|wins|swins|emul|bwins|bx86|bx86gcc|bmarm)(/|$)"
LIVE_ARM_KERNEL = r"kernel/eka/kernel/arm/(cache_external|cache_maintenance|cache|cexec|cglobals|cipc|ckernel|cutils)\.cpp$"
LIVE_ARM_MM = r"kernel/eka/memmodel/epoc/flexible/arm/(xipc|xkernel|xsched)\.cpp$"
K = "kernel/eka/"
FS = "userlibandfileserver/fileserver/"
# build files the build or legacy repo reads; every other .mmp/.mmh/.def of kept code has no consumer and is dropped
READ_BY_BUILD = {
    K + "ewsrv/ektran.mmp",
    K + "ewsrv/econs.mmp",
    K + "euser/rpipe.mmp",
    K + "compsupp/symcpp/scppnwdl.mmp",
    "userlibandfileserver/domainmgr/group/domaincli.mmp",
    "userlibandfileserver/domainmgr/group/domainsrv.mmp",
    *(
        K + "eabi/" + d
        for d in ["euseru.def", "ekdata.def", "rpipeu.def", "econs.def", "ektran.def"]
    ),
    *(
        K + "compsupp/eabi/" + d
        for d in ["drtaeabiu.def", "dfpaeabiu.def", "scppnwdlu.def"]
    ),
    FS + "eabi/efileu.def",
    FS + "eabi/efsrvu.def",
    "userlibandfileserver/domainmgr/eabi/domaincliu.def",
    "halservices/hal/eabi/halu.def",
}
NO_CONSUMER = (
    "no consumer: build's emitters list their own TUs; recover from tag pre-layout-v2"
)
RULES = [
    # (regex, target prefix replacing the match, status, note)
    (
        DEAD,
        None,
        "drop",
        "x86, WINS emulator and RVCT/ARMv4 ABI ports: no supported target uses them",
    ),
    (
        r"(^|/)[^/]*\.mrp$|(^|/)base_e32[^/]*$|(^|/)(doit|tests)\.cmd$",
        None,
        "drop",
        "Symbian release packaging",
    ),
    (
        r"^(brdbootldr|bsptemplate)/",
        None,
        "drop",
        "2010 board bootloaders and BSP templates; boards/README.md replaces them",
    ),
    (r"^kernelhwsrv_info/", None, "drop", "Symbian package metadata"),
    (
        r"^(package_definition|package_map|build\.config)\.xml$",
        None,
        "drop",
        "Symbian package system; layout.toml replaces it",
    ),
    (r"^(README\.md|CLAUDE\.md|\.gitignore)$", "", "move", "repository root"),
    (
        r"^baseport/arm64/bonito_variant/probes/",
        "debug/probes/bonito/",
        "own",
        "bring-up probes: bare-metal EL0/AArch32 tests",
    ),
    # executive and the system-call ABI
    (
        K + r"kernel/(execs\.txt|genexec\.pl)$",
        "abi/exec/",
        "move",
        "one exec table; generates the kernel dispatch and e32-rs execs.rs",
    ),
    (
        LIVE_ARM_KERNEL,
        "arch/arm64/eka-arm/kernel/",
        "move",
        "ARMv7 C++ the arm64 kernel still links: fold into arch/arm64",
    ),
    (
        K + r"kernel/arm/byte_pair\.cia$",
        "services/files/loader/classic/arch/arm32/",
        "move",
        "EFILE's byte-pair decompressor (build kernel/build_efile.sh)",
    ),
    (
        K + r"kernel/arm/",
        None,
        "drop",
        "ARMv5-v7 kernel assembly, replaced by arch/arm64",
    ),
    (
        K + r"kernel/zlib/",
        "debug/crash/zlib/",
        "plan",
        "the crash logger's compressor, for KM4 crash records",
    ),
    (
        K + r"kernel/(crash|smon|kdebug|.*monitor)",
        "debug/crash/",
        "plan",
        "crash logger and monitor sources, for KM4 crash records",
    ),
    (K + r"kernel/", "core/executive/", "move", "processes, threads, IPC, objects"),
    (
        K + r"nkern/nklib\.cpp$",
        "core/nanokernel/",
        "move",
        "the one uniprocessor file the SMP nanokernel links",
    ),
    (
        K + r"nkern/",
        None,
        "drop",
        "uniprocessor nanokernel; the SMP one is the only one",
    ),
    (
        K + r"nkernsmp/arm/",
        None,
        "drop",
        "ARMv7 SMP assembly, replaced by arch/arm64/cpu",
    ),
    (
        K + r"nkernsmp/nk_mon\.cpp$",
        "debug/crash/",
        "plan",
        "the nanokernel's crash-monitor hooks",
    ),
    (
        K + r"nkernsmp/",
        "core/nanokernel/",
        "move",
        "SMP scheduler, DFCs, timers, IRQ dispatch",
    ),
    (
        K + r"klib/arm/",
        None,
        "drop",
        "ARMv5 kernel-library assembly; the C++ versions are built",
    ),
    (K + r"klib/", "core/klib/", "move", ""),
    (
        K + r"common/arm/",
        "runtime/classic/euser/arch/arm32/common/",
        "move",
        "AArch32 assembly in the Classic euser (live)",
    ),
    (
        K + r"common/",
        "lib/common/",
        "move",
        "compiled into the kernel and into the Classic euser: descriptors, heap, arrays",
    ),
    # memory
    (
        LIVE_ARM_MM,
        "arch/arm64/eka-arm/mmu/",
        "move",
        "ARMv7 C++ the arm64 memory model still links",
    ),
    (
        K + r"memmodel/epoc/flexible/(mmu/)?arm/",
        None,
        "drop",
        "replaced by arch/arm64/mmu",
    ),
    (
        K + r"memmodel/epoc/(moving|multiple|direct)/",
        None,
        "drop",
        "pre-ARMv6 memory models; flexible is the only one",
    ),
    (
        K + r"memmodel/epoc/flexible/mmonitor\.cpp$",
        "debug/crash/",
        "plan",
        "the memory model's crash-monitor hooks",
    ),
    (
        K + r"memmodel/epoc/flexible/",
        "core/memory/flexible/",
        "move",
        "the virtual memory core",
    ),
    (
        K + r"memmodel/epoc/mmubase/mmubase\.cpp$",
        None,
        "drop",
        "the pre-flexible MMU base; the flexible model doesn't build it",
    ),
    (K + r"memmodel/epoc/mmubase/", "core/memory/mmubase/", "move", ""),
    (K + r"memmodel/epoc/", "core/memory/", "move", ""),
    (K + r"memmodel/", "core/memory/", "move", ""),
    # headers, split by audience; the installed suffix (#include <kernel/kern_priv.h>) is kept under each root
    (
        K + r"include/memmodel/epoc/(moving|multiple|direct)/",
        None,
        "drop",
        "headers of the removed memory models",
    ),
    (
        K + r"include/memmodel/epoc/mmubase/(mmubase|demand_paging|ramcache)\.h$",
        None,
        "drop",
        "headers of the pre-flexible MMU base",
    ),
    (
        K
        + r"include/(kernel/arm/(boot[^/]*|vfpsupport\.h)|(nkern|nkernsmp)/arm/|memmodel/epoc/flexible/arm/mmboot\.h)",
        None,
        "drop",
        "ARMv5-v7 bootstrap, VFP and nanokernel headers nothing built includes",
    ),
    (
        K + r"include/(kernel|memmodel/epoc/flexible)/arm/",
        "arch/arm64/eka-arm/include/\\1/arm/",
        "move",
        "ARM headers still on the include path",
    ),
    (
        K + r"include/kernel/(crash[^/]*|monitor\.h|kdebug[^/]*|debug\.h)$",
        "debug/crash/include/kernel/",
        "plan",
        "crash and monitor interfaces, for KM4",
    ),
    (
        K
        + r"include/drivers/(mmc|mmccd_ifc|pccard|pccd_|pbus|sdcard|ethernet|soundsc|otgdi|usbdi_|nanddevice|crashflash|xyin|uart16550|flash_media|display|emmcptn)",
        None,
        "drop",
        "headers of removed drivers",
    ),
    (
        K
        + r"include/drivers/(?=dma|iic|resource|resman|usbc|hcr|rpmb|btrace|binpower|smppower)",
        "include/drivers/",
        "plan",
        "APIs of the frameworks kept for a stage",
    ),
    (
        K + r"include/drivers/(?=comm|dpipe|locmedia)",
        "include/drivers/",
        "move",
        "framework APIs for kernel-side drivers",
    ),
    (
        K + r"include/drivers/",
        "include/drivers/",
        "triage",
        "no built code includes them (ADC, GPIO, I2S, RTC): qualify or drop in NEK2b",
    ),
    (K + r"include/kernel/", "include/kernel/", "move", "the kernel-side DDK"),
    (K + r"include/(nkern|nkernsmp)/", "include/nanokernel/\\1/", "move", ""),
    (K + r"include/memmodel/", "include/memory/memmodel/", "move", ""),
    (
        K + r"include/d32(comm|locd|public)\.",
        "include/public/",
        "move",
        "user-side LDD interfaces the build compiles",
    ),
    (
        K + r"include/d32",
        "include/public/",
        "triage",
        "user-side LDD interfaces nothing here builds: grep build/src on atlas before deciding",
    ),
    (K + r"include/[^/]*\.zip$", None, "drop", "genexec test archives"),
    (
        K + r"include/",
        "include/public/",
        "move",
        "the Classic SDK, installed paths kept; pointer types move to include/abi (NEK4)",
    ),
    # Classic user-side runtime
    (
        K + r"euser/(euser_v[4-6][^/]*|emulator)\.mmp$",
        None,
        "drop",
        "ARMv4-v6 and emulator builds of euser",
    ),
    (
        K + r"euser/epoc/arm/",
        "runtime/classic/euser/arch/arm32/",
        "move",
        "AArch32 EL0 code of the Classic euser",
    ),
    (K + r"euser/", "runtime/classic/euser/", "move", "EUSER.DLL"),
    (
        K + r"compsupp/(rvct/|rvct\.h|rt_\d_\d\.zip|ARM$)",
        None,
        "drop",
        "RVCT runtime; GCC builds link libgcc and libsupc++",
    ),
    (
        K + r"compsupp/",
        "runtime/classic/compiler-support/",
        "move",
        "EABI helpers for Classic code",
    ),
    (
        K + r"eabi/",
        "runtime/classic/eabi/",
        "move",
        "frozen Classic export ordinals, where <mmp dir>/../eabi finds them (euser, rpipe, econs, ektran)",
    ),
    (
        K + r"ewsrv/",
        "runtime/classic/console/",
        "move",
        "EKTRAN and ECONS, the text console ESHELL uses",
    ),
    # kernel frameworks: what drivers plug into
    (
        K + r"drivers/locmedia/",
        "frameworks/media/locmedia/",
        "move",
        "local media subsystem (ELOCD)",
    ),
    (K + r"drivers/medint/", "frameworks/media/medint/", "move", "internal RAM drive"),
    (
        K + r"drivers/ecomm/(arm/)?uart16550",
        None,
        "drop",
        "16550 UART PDD: no board has one",
    ),
    (K + r"drivers/ecomm/", "frameworks/comm/ecomm/", "move", "serial LDD"),
    (K + r"drivers/pipe/", "frameworks/pipe/", "move", "RPipe LDD (P.I.P.S. pipe())"),
    (
        K + r"drivers/(usbc|usbcc)/",
        "frameworks/usb/\\1/",
        "plan",
        "Symbian's USB device LDDs: decide keep or drop; architecture.md extends DWC3 SwitchFunctions()",
    ),
    (
        K + r"drivers/dma/",
        "frameworks/dma/",
        "plan",
        "DMA framework for NEK3's DMA clients",
    ),
    (
        K + r"drivers/(power|resourceman|resmanus)/",
        "frameworks/power/\\1/",
        "plan",
        "power and resource manager for suspend (D8)",
    ),
    (K + r"drivers/paging/", "frameworks/paging/", "plan", "demand paging from ROFS"),
    (
        K + r"drivers/(trace|debug)/",
        "debug/trace/\\1/",
        "plan",
        "BTrace and run-mode debug",
    ),
    (
        K + r"drivers/hcr/",
        "frameworks/hcr/",
        "plan",
        "hardware configuration repository; evaluate as the board.toml runtime",
    ),
    (
        K + r"drivers/iic/",
        "frameworks/iic/",
        "plan",
        "I2C/SPI bus framework geni_i2c could plug into",
    ),
    (
        K + r"drivers/rpmb/",
        "frameworks/rpmb/",
        "plan",
        "eMMC replay-protected storage for secrets",
    ),
    (
        K + r"drivers/(media|bsp|eabi)/",
        "frameworks/misc/\\1/",
        "plan",
        "small framework glue, review in NEK2",
    ),
    (
        K + r"drivers/",
        None,
        "drop",
        "PC Card, MMC stack, ATA, LFFS, Ethernet, USB host, sound and display LDDs: replaced by NeoSymbian drivers or unused",
    ),
    (K + r"debug/trkdummyapp/", None, "drop", "TRK stub"),
    (K + r"debug/", "debug/trace/", "plan", "OST and UTrace"),
    (
        K + r"(extension|rombuild|personality)/",
        None,
        "drop",
        "SBSv2 build glue, old ROM obey files, RTOS personality layer",
    ),
    (K + r"bld\.inf$", "include/", "move", "PRJ_EXPORTS for build's epoc32_export.py"),
    (K + r"generic\.inf$", "include/", "move", "included by bld.inf"),
    (K + r"[^/]+$", None, "drop", "SBS build and release files"),
    # file server and services
    (
        FS + r"sfile/sf_lwins\.cpp$",
        None,
        "drop",
        "WINS loader",
    ),
    (
        FS
        + r"sfile/(sf_ldr|sf_lepoc|sf_image|sf_decomp|sf_inflate|sf_deflate|sf_pgcompr|sf_cache\.|sf_cache\.h)",
        "services/files/loader/classic/",
        "move",
        "the E32 image loader; NEK5 adds loader/native",
    ),
    (
        FS + r"sfile/(sf_plugin|Sf_plugin)",
        "services/files/server/plugins/",
        "move",
        "the F32 plugin framework",
    ),
    (
        FS + r"sfile/",
        "services/files/server/",
        "move",
        "EFILE.EXE",
    ),
    (
        FS + r"sfsrv/",
        "services/files/client/",
        "move",
        "EFSRV.DLL",
    ),
    (
        FS + r"estart/",
        "services/files/startup/estart/",
        "move",
        "",
    ),
    (
        FS + r"automounter/",
        "services/files/startup/automounter/",
        "move",
        "",
    ),
    (
        FS + r"srom/",
        "services/files/filesystems/rom/",
        "move",
        "",
    ),
    (
        FS + r"srofs/",
        "services/files/filesystems/rofs/",
        "move",
        "",
    ),
    (
        FS + r"scomp/",
        "services/files/filesystems/composite/",
        "move",
        "",
    ),
    (
        FS + r"sfat32/",
        "services/files/filesystems/fat/",
        "move",
        "ELOCAL.FSY (FAT32 + long names)",
    ),
    (
        FS + r"sfat/filesystem_fat\.h$",
        "services/files/filesystems/fat/legacy-sfat/",
        "move",
        "ESHELL includes it; switch build to sfat32 then drop",
    ),
    (
        FS + r"sfat/",
        None,
        "drop",
        "FAT12/16-only plugin; the build uses sfat32",
    ),
    (
        FS + r"smassstorage/",
        "services/usb/mass-storage/",
        "plan",
        "raw export (FS6, parked)",
    ),
    (
        FS + r"shostmassstorage/",
        None,
        "drop",
        "USB host mass storage: no host port planned",
    ),
    (
        FS + r"etshell/",
        "user/shells/eshell/",
        "move",
        "ESHELL",
    ),
    (
        FS + r"eabi/",
        "services/files/eabi/",
        "move",
        "efsrv/efile export ordinals, beside services/files/build",
    ),
    (
        FS + r"inc/",
        "services/files/inc/",
        "move",
        "F32 SDK headers; ../inc from services/files/build keeps resolving",
    ),
    (FS + r"group/", "services/files/build/", "move", ""),
    (
        FS + r"(fs_utils|ftrace|rom|runtests)/",
        "services/files/support/\\1/",
        "move",
        "",
    ),
    (r"userlibandfileserver/domainmgr/", "services/domain-manager/", "move", ""),
    (r"userlibandfileserver/", "services/files/", "move", ""),
    (
        r"halservices/hal/",
        "runtime/hal/",
        "move",
        "HAL.DLL and the HAL attribute tables",
    ),
    # tests
    (
        r"kerneltest/e32test/nkernsa/(arm/|nirqx\.cpp$)",
        None,
        "drop",
        "ARMv7 nkernsa glue, replaced by nkernsa/arm64",
    ),
    (r"kerneltest/e32test/nkernsa/", "tests/nanokernel/", "move", "nkernsa"),
    (
        r"kerneltest/e32test/(pccd|lffs|ethernet|personality|digitiser|emi|multimedia|traces_t_usb[^/]*)/",
        None,
        "drop",
        "tests of removed code",
    ),
    (
        r"kerneltest/e32test/",
        "tests/kernel/e32test/",
        "triage",
        "NEK0 qualifies groups; delete what tests removed code",
    ),
    (
        r"kerneltest/f32test/",
        "tests/files/",
        "triage",
        "F32 tests, qualified with NEK1 and ext4",
    ),
    (r"kerneltest/e32utils/", "tools/target/", "triage", "on-device utilities"),
]
RULES = [(re.compile(r), t, s, n) for r, t, s, n in RULES]

# folders the new layout adds with no source yet (shown in the proposal)
NEW = {
    "layout.toml": "every path's owner; the generator and a CI check fail on an unowned file",
    "layout/paths.json": "generated from layout.toml; build's kpaths reads it (old path -> new path)",
    "Cargo.toml": "root workspace: kernel-side Rust crates (NEK5+) live beside their C++ component",
    "LICENSES": "EPL-1.0, EPL-2.0, Apache-2.0 texts",
    "include/abi/classic": "NEK4: 32-bit TUintPtr/TLinAddr for Classic code (from e32def.h)",
    "include/abi/native": "NEK5: LP64 pointer types",
    "include/neo/monitor.h": "A64_MONCMD registry, empty in release builds; a64_dbgmon.h is included by 7 drivers today",
    "abi/classic/layout-probes": "NEK4: frozen sizes and offsets, compiled with the Classic toolchain",
    "abi/classic/ordinals.json": "generated index of every .def file; the .def files stay where <mmp dir>/../eabi finds them",
    "abi/native": "NEK5: ELF64 identity note and native exec numbers",
    "arch/arm64/syscall/native": "NEK5: the native executive-call decoder",
    "core/compat/classic": "NEK4/5: 32-bit user structs and IPC arguments translated in the LP64 kernel",
    "core/executive/posix": "NEK6: process and file-descriptor calls for the native runtime",
    "frameworks/media/partition": "NEK1: the read-only MBR/GPT classifier and its fixtures",
    "frameworks/media/partition/gpt": "the four GPT parsers merge here (qcom_fat16, qcom_sdhci, qcom_bootctrl, a64_dbgmon)",
    "frameworks/usb/functions/mtp": "NEK6: MTP and PTP functions",
    "drivers/clk/qcom": "GCC clock votes, when the per-SoC pairs unify",
    "drivers/pinctrl/qcom": "TLMM pin setup, when the per-SoC pairs unify",
    "drivers/regulator/qcom": "RPMh regulator votes, when the per-SoC pairs unify",
    "drivers/interconnect/qcom": "RPMh bandwidth votes, when the per-SoC pairs unify",
    "platform/qcom/common": "nothing yet: the shared driver APIs are in include/drivers/qcom",
    "platform/qcom/sdm670/soc.toml": "MMIO, IRQs, clocks, resets, DMA limits, SMMU streams",
    "platform/qcom/sdm845/soc.toml": "the same for SDM845",
    "platform/qemu-virt/soc.toml": "QEMU virt resources",
    "boards/pixel3a-common": "what bonito and sargo share",
    "boards/bonito/board.toml": "replaces variant.conf: last step of NEK2b",
    "boards/sargo/board.toml": "replaces variant.conf: last step of NEK2b",
    "boards/fajita/board.toml": "replaces variant.conf: last step of NEK2b",
    "boards/qemu/board.toml": "replaces variant.conf: last step of NEK2b",
    "services/files/loader/native": "NEK5: the native ELF64 loader",
    "services/files/server/sources.txt": "EFILE's TU list, read by build instead of hard-coding it",
    "services/files/namespace": "known folders: Phone storage, Downloads",
    "services/files/filesystems/ext4": "NEK6: C++ adapter; the Rust core lives in neohw",
    "services/usb/manager": "NEK6: USB modes, authorization, session state",
    "runtime/native": "NEK5: LP64 startup and executive bindings",
    "runtime/native/libc": "NEK6: the native C library",
    "tests/hw": "per-board hardware probes and checks",
}

# paths other repos read today: (old path or folder, consumers); gen.py computes the new path
DEPENDS = [
    (
        K + "kernel/execs.txt",
        "build toolchain/genexec.sh, e32-rs virt.yml (gen_execs.py)",
    ),
    (
        K + "eabi/euseru.def",
        "build emitters (euser, efile, devlink), browser symbian-sdk.sh",
    ),
    (FS + "eabi/efsrvu.def", "build emitters (efsrv, devlink)"),
    (FS + "eabi/efileu.def", "build emitters (efile, devlink)"),
    ("halservices/hal/eabi/halu.def", "build emitter devlink"),
    (
        B + "tools/",
        "build neo, Dockerfile, e32image.py, build-user-manifest.sh, build.yml; e32-rs virt.yml",
    ),
    (B + "common/estart.txt", "build emitters (elocal), build-user-manifest.sh"),
    (B + "common/user/hal/", "build emitter hal_device"),
    (
        B + "common/user/keymap/",
        "build emitter ekdata, build-user-manifest.sh, legacy components.py",
    ),
    (K + "compsupp/gcce/", "legacy components.py (drtaeabi, dfpaeabi)"),
    (K + "compsupp/eabi/drtaeabiu.def", "legacy components.py"),
    (
        K + "compsupp/symcpp/",
        "build symbian_gcc_prefix.h, legacy components.py (scppnwdl, symcpp.h)",
    ),
    (K + "ewsrv/ektran.mmp", "build emitter components.py"),
    (K + "ewsrv/econs.mmp", "build emitter components.py"),
    (K + "euser/rpipe.mmp", "legacy components.py"),
    (
        "userlibandfileserver/domainmgr/group/",
        "build emitter components.py (domaincli, domainsrv)",
    ),
    (K + "kernel/arm/byte_pair.cia", "build kernel/build_efile.sh"),
    (FS + "sfat/filesystem_fat.h", "build emitter eshell (-I FS/sfat)"),
    (
        "kerneltest/e32test/arm64/t_a64_serial.mmp",
        "build emitter components.py (NEOCOM.EXE)",
    ),
    (
        K + "include/",
        "build symcc, epoc32_export.py and every emitter (-I kernel/eka/include)",
    ),
]
