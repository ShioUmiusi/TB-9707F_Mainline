"""Regression tests for passive capabilities versus boot-time probes."""

import unittest

from timing import check_bootargs, check_instrumentation, check_payload


def profile(keys):
    return ['CONFIG_' + key + '=y' for key in keys.split()]


class TimingTests(unittest.TestCase):
    def test_distro_capabilities(self):
        check_instrumentation(profile("""
            DEBUG_KERNEL DEBUG_INFO DEBUG_INFO_BTF SCHED_CLASS_EXT PM_DEBUG
            DEBUG_FS FTRACE FUNCTION_TRACER DYNAMIC_FTRACE KPROBES KPROBE_EVENTS
            DYNAMIC_DEBUG UPROBE_EVENTS BPF_EVENTS BPF_LSM BOOTTIME_TRACING
            DEBUG_KMEMLEAK DEBUG_KMEMLEAK_DEFAULT_OFF
        """))
        check_bootargs('console=tty0 ftrace=nop debug_pagealloc=off kmemleak=off', 'DT')

    def test_active_instrumentation(self):
        for key in ('FUNCTION_TRACER', 'KASAN', 'KCSAN', 'PROVE_LOCKING',
                    'DEBUG_KMEMLEAK', 'DEBUG_PAGEALLOC_ENABLE_DEFAULT',
                    'FTRACE_STARTUP_TEST', 'KPROBES_SANITY_TEST'):
            with self.subTest(key=key), self.assertRaisesRegex(SystemExit, key):
                check_instrumentation(profile(key))

    def test_boot_activation(self):
        for arg in ('ftrace=function_graph', 'trace_event=sched:*', 'tp_printk',
                    'kprobe_event=p:probe,foo', 'earlycon', 'initcall_debug',
                    'trace_trigger=timer', 'msm.dyndbg=+p', 'kmemleak=on',
                    'debug_pagealloc=on'):
            with self.subTest(arg=arg):
                with self.assertRaises(SystemExit):
                    check_bootargs('console=tty0 ' + arg, 'DT')
                with self.assertRaises(SystemExit):
                    check_instrumentation(['CONFIG_CMDLINE="quiet ' + arg + '"'])

    def test_patch_additions(self):
        check_payload('patches/remove.patch', b'-trace_printk("old");\n+return 0;')
        check_payload('patches/driver.patch', b'+static int panel_probe(void)\n')
        for code in (b'trace_printk ("tick");', b'trace_puts("tick");',
                     b'register_kretprobe(&rp);', b'register_trace_sched_switch(f, 0);',
                     b'register_ftrace_function(&ops);', b'regpoke();'):
            with self.subTest(code=code), self.assertRaises(SystemExit):
                check_payload('patches/debug.patch', b'+    ' + code)


if __name__ == '__main__':
    unittest.main()
