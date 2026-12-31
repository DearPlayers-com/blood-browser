.intel_syntax noprefix
cmp QWORD PTR [r9+8],0
jne fail
mov rax,[r9+24]
cmp rax,1
jbe fail
cmp rax,[rsp+24]
ja fail
dec rax
imul rax,rax,56
add rax,[rsp+16]
cmp DWORD PTR [rax+32],0
jne fail
mov r10d,[rax+8]
cmp r10,[r9+48]
jne fail
mov r10d,[rax+12-56]
cmp r10,[rsp+56]
jae fail
mov r11,[rsp+48]
mov r11,[r11+r10*8]
test r11,r11
jz fail
mov r10d,[rax+16]
cmp r10,[r9+40]
ja fail
cmp r10d,[rax+24]
jbe fail
mov [r9+32],r10
cmp DWORD PTR [rax],-1
je no_window
mov r10d,[rax]
mov [r9+32],r10
mov r10d,[rax+16]
no_window:
shl r10,3
sub rdi,r10
mov r10d,[rax+24]
mov [rdi+r10*8],rsi
mov r10d,[rax+16-56]
lea rdi,[rdi+r10*8]
dec QWORD PTR [r9+24]
inc QWORD PTR [r9+80]
jmp r11
fail:
mov eax,[r9+104]
shl rax,32
or rax,r8
ret
