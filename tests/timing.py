"""Release checks for active instrumentation on the Y700."""

import re


# BTF, sched_ext, perf, debugfs and dormant tracing APIs are allowed.
# Block instrumentation that runs by default, including tracer self-tests.
BLOCKED = frozenset("""
    KASAN KCSAN PROVE_LOCKING DEBUG_LOCK_ALLOC DEBUG_ATOMIC_SLEEP
    DEBUG_PREEMPT LOCK_STAT DEBUG_PAGEALLOC_ENABLE_DEFAULT
    FTRACE_STARTUP_TEST KPROBES_SANITY_TEST RING_BUFFER_STARTUP_TEST
    EVENT_TRACE_STARTUP_TEST FTRACE_SORT_STARTUP_TEST PREEMPTIRQ_DELAY_TEST
    KPROBE_EVENT_GEN_TEST SYNTH_EVENT_GEN_TEST
""".split())

# Keep the existing board-specific bring-up signatures.
DIAGNOSTIC = re.compile(
    rb'initcall_debug|keep_bootcon|earlycon=|regpoke|smbdump|Q6ASM-RD'
    rb'|trace_printk\(|#define NVT_DEBUG 1|Adreno first open after'
)
# Only added driver code, so removing a diagnostic remains possible.
HOOK = re.compile(
    rb'\b(?:trace_(?:v?printk|bprintk|puts)|__trace_printk|'
    rb'register_k(?:ret)?probes?|register_fprobe(?:_ips|_syms)?|register_ftrace_function|'
    rb'register_trace_\w+|tracepoint_probe_register(?:_prio)?)\s*\('
)
BOOT = re.compile(
    r'(?:^|\s)"?(?:earlycon|initcall_debug|keep_bootcon|tp_printk|'
    r'trace_event|trace_trigger|trace_instance|kprobe_event|'
    r'(?:kmemleak|debug_pagealloc)=(?:on|1)|'
    r'(?:[\w-]+\.)?dyndbg|ddebug_query|ignore_loglevel|'
    r'ftrace(?!=(?:nop|off)(?=["\s]|$)))(?=[="\s]|$)'
)


def check_payload(name, data):
    if name.startswith('patches/'):
        # Scan the post-image context too for the original board signatures.
        lines = data.splitlines()
        added = b'\n'.join(line[1:] for line in lines
                          if line.startswith(b'+') and not line.startswith(b'+++ '))
        if HOOK.search(added):
            raise SystemExit('Review timing probe in ' + name)
        data = b'\n'.join(line for line in lines if not line.startswith(b'-'))
    if DIAGNOSTIC.search(data):
        raise SystemExit('Review diagnostic in ' + name)


def check_bootargs(args, source):
    match = BOOT.search(args)
    if match or DIAGNOSTIC.search(args.encode()):
        raise SystemExit('Review tracing or diagnostic boot arguments in ' + source)


def check_instrumentation(cfg):
    enabled = set()
    for line in cfg:
        key, _, value = line.partition('=')
        if key == 'CONFIG_CMDLINE':
            check_bootargs(value.strip('"'), key)
        if key.startswith('CONFIG_') and value in ('y', 'm'):
            enabled.add(key[7:])
    if 'DEBUG_KMEMLEAK' in enabled and 'DEBUG_KMEMLEAK_DEFAULT_OFF' not in enabled:
        raise SystemExit('DEBUG_KMEMLEAK must default to off')
    blocked = sorted(BLOCKED & enabled)
    if blocked:
        raise SystemExit('Timing instrumentation: ' + ', '.join(blocked))
    if 'FUNCTION_TRACER' in enabled and 'DYNAMIC_FTRACE' not in enabled:
        raise SystemExit('FUNCTION_TRACER requires DYNAMIC_FTRACE for release')
    if 'BOOT_CONFIG_EMBED' in enabled:
        raise SystemExit('Review embedded bootconfig before release')
