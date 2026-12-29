/* Memory of the QEMU machine mps2-an500. QEMU loads every section directly to its address */
ENTRY(resetHandler)

MEMORY
{
    CODE (rx)  : ORIGIN = 0x00000000, LENGTH = 4M
    DATA (rwx) : ORIGIN = 0x20000000, LENGTH = 4M
}

SECTIONS
{
    .vectors : { KEEP(*(.vectors)) } > CODE
    .text : { *(.text*) *(.rodata*) } > CODE
    .init_array :
    {
        PROVIDE_HIDDEN(__preinit_array_start = .);
        PROVIDE_HIDDEN(__preinit_array_end = .);
        PROVIDE_HIDDEN(__init_array_start = .);
        KEEP(*(.init_array*))
        PROVIDE_HIDDEN(__init_array_end = .);
        PROVIDE_HIDDEN(__fini_array_start = .);
        KEEP(*(.fini_array*))
        PROVIDE_HIDDEN(__fini_array_end = .);
    } > CODE
    .ARM.exidx : { __exidx_start = .; *(.ARM.exidx*) *(.ARM.extab*) __exidx_end = .; } > CODE
    .data : { *(.data*) } > DATA
    .bss (NOLOAD) : { bssStart = .; *(.bss*) *(COMMON) . = ALIGN(8); bssEnd = .; } > DATA
    end = .;
    stackTop = ORIGIN(DATA) + LENGTH(DATA);
}
