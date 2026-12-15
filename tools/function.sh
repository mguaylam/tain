#!/bin/sh
# Print the disassembly of one function.
#   function.sh core.asm 'ChoreographyHandlerC::SendPlayChoreoReport'
[ $# -eq 2 ] || { echo "usage: $0 FILE.asm 'Class::Function'" >&2; exit 2; }
awk -v p="<$2" 'index($0,p) && /^[0-9a-f]+ </ && !/@plt/ {f=1} f && /^$/ {exit} f' "$1"
