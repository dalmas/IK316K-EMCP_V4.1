.syntax unified
.arch armv7-a
.arm

.section .text
.global _start
.type _start, %function
_start:
    @ ARM EABI write(1, message, length)
    mov r0, #1
    ldr r1, =message
    ldr r2, =message_end
    sub r2, r2, r1
    mov r7, #4
    svc #0

1:
    @ ARM EABI pause(); remain alive without touching storage.
    mov r7, #29
    svc #0
    b 1b

.section .rodata
message:
    .ascii "IK316 RAM init reached; no eMMC mounts performed.\n"
message_end:
