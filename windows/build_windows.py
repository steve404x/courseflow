#!/usr/bin/env python3
"""Build genuine x86-64 Windows PE setup, desktop launch and uninstall executables.

The native stub uses only Windows APIs and starts the OS PowerShell executable
from its absolute System32 path. No external compiler or Python is required on
the user's Windows machine. Setup has an embedded ZIP with the app sources, and
downloads the official MSYS2 runtime and signed UCRT64 packages at install time.

Reproducible on Linux with Python 3 and GNU binutils (as, nm, objcopy).
"""
from pathlib import Path
import argparse,base64,io,struct,subprocess,tempfile,zipfile,hashlib,sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
VERSION='2.2.1'
MAGIC=b'CFW213PK'
DLLS={
    'KERNEL32.dll':['GetModuleFileNameW','GetSystemDirectoryW','SetEnvironmentVariableW','CreateProcessW','ExitProcess'],
    'USER32.dll':['MessageBoxW'],
}

def align(n,a):return (n+a-1)&~(a-1)
def u16(s):return (s+'\0').encode('utf-16le')
def encoded(script):return base64.b64encode(script.encode('utf-16le')).decode()
def bytes_asm(data):
    return '\n'.join('.byte '+','.join(str(x) for x in data[i:i+24]) for i in range(0,len(data),24))

AS=''' .intel_syntax noprefix
.section .text
.global entry
entry:
 sub rsp, 88
 xor ecx, ecx
 lea rdx, [rip+own_path]
 mov r8d, 32768
 call qword ptr [rip+iat_GetModuleFileNameW]
 test eax,eax
 jz failed
 cmp eax,32768
 jae failed
 lea rcx,[rip+env_name]
 lea rdx,[rip+own_path]
 call qword ptr [rip+iat_SetEnvironmentVariableW]
 test eax,eax
 jz failed
 lea rcx,[rip+sys_path]
 mov edx,32768
 call qword ptr [rip+iat_GetSystemDirectoryW]
 test eax,eax
 jz failed
 cmp eax,32700
 jae failed
 lea rdi,[rip+sys_path]
 lea rdi,[rdi+rax*2]
 lea rsi,[rip+ps_suffix]
copy_suffix:
 mov ax,word ptr [rsi]
 mov word ptr [rdi],ax
 add rsi,2
 add rdi,2
 test ax,ax
 jne copy_suffix
 mov dword ptr [rip+startup],104
 lea rcx,[rip+sys_path]
 lea rdx,[rip+command_line]
 xor r8d,r8d
 xor r9d,r9d
 mov qword ptr [rsp+32],0
 mov qword ptr [rsp+40],{flags}
 mov qword ptr [rsp+48],0
 mov qword ptr [rsp+56],0
 lea rax,[rip+startup]
 mov qword ptr [rsp+64],rax
 lea rax,[rip+process_info]
 mov qword ptr [rsp+72],rax
 call qword ptr [rip+iat_CreateProcessW]
 test eax,eax
 jz failed
 xor ecx,ecx
 call qword ptr [rip+iat_ExitProcess]
failed:
 xor ecx,ecx
 lea rdx,[rip+err_text]
 lea r8,[rip+err_title]
 mov r9d,16
 call qword ptr [rip+iat_MessageBoxW]
 mov ecx,1
 call qword ptr [rip+iat_ExitProcess]
 int3
env_name:
{env}
ps_suffix:
{suffix}
err_text:
{error}
err_title:
{title}
.balign 4096,0
data_start:
.balign 8
own_path: .zero 65536
sys_path: .zero 65536
startup: .zero 104
process_info: .zero 24
command_line:
{command}
.balign 8
{slots}
'''

def build_native(script,show_console=False):
    command='powershell.exe -NoLogo -NoProfile -NonInteractive -Sta -EncodedCommand '+encoded(script)
    if len(command)>=32768:raise ValueError('PowerShell command line too long')
    slots=[]
    for funcs in DLLS.values():
        slots += [f'iat_{fn}: .quad 0' for fn in funcs]+['.quad 0']
    asm=AS.format(flags=16 if show_console else 0x08000000,env=bytes_asm(u16('COURSEFLOW_SELF')),
                  suffix=bytes_asm(u16(r'\WindowsPowerShell\v1.0\powershell.exe')),
                  error=bytes_asm(u16('Unable to start Windows PowerShell. CourseFlow requires Windows 10 or 11.')),
                  title=bytes_asm(u16('CourseFlow by Avanish')),command=bytes_asm(u16(command)),slots='\n'.join(slots))
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);(d/'stub.s').write_text(asm)
        subprocess.run(['as','--64',str(d/'stub.s'),'-o',str(d/'stub.o')],check=True)
        subprocess.run(['objcopy','-O','binary','-j','.text',str(d/'stub.o'),str(d/'stub.bin')],check=True)
        rel=subprocess.check_output(['objdump','-r',str(d/'stub.o')],text=True)
        if 'RELOCATION RECORDS' in rel:raise RuntimeError('Unexpected unresolved native stub relocation')
        syms={l.split()[-1]:int(l.split()[0],16) for l in subprocess.check_output(['nm','-n',str(d/'stub.o')],text=True).splitlines() if len(l.split())==3}
        raw=(d/'stub.bin').read_bytes()
    split=syms['data_start'];assert split%4096==0
    text=raw[:split];data=bytearray(raw[split:]);text_rva=0x1000;data_rva=text_rva+split
    def append(blob,a=1):
        data.extend(b'\0'*(-len(data)%a));rva=data_rva+len(data);data.extend(blob);return rva
    import_records=[]
    for dll,funcs in DLLS.items():
        dll_name=append(dll.encode('ascii')+b'\0')
        names=[append(b'\0\0'+fn.encode('ascii')+b'\0',2) for fn in funcs]
        lookup=append(struct.pack('<'+'Q'*(len(names)+1),*names,0),8)
        start=syms['iat_'+funcs[0]]-split
        for j,rva in enumerate(names):struct.pack_into('<Q',data,start+j*8,rva)
        import_records.append(struct.pack('<IIIII',lookup,0,0,dll_name,data_rva+start))
    imports=b''.join(import_records)+bytes(20)
    import_rva=append(imports,4)
    first_iat=syms['iat_'+next(iter(DLLS.values()))[0]]+text_rva
    last_iat=syms['iat_MessageBoxW']+text_rva+16
    # A no-op absolute relocation block allows ASLR: every real reference in
    # the stub is RIP-relative, and the loader fills the import slots.
    reloc_rva=align(data_rva+len(data),4096)
    reloc=struct.pack('<IIHH',text_rva,12,0,0)
    # PE32+, three sections, DOS header/stub + NT file header.
    peoff=0x80
    dos=bytearray(peoff);dos[:2]=b'MZ';struct.pack_into('<I',dos,0x3c,peoff)
    section_blobs=[(b'.text',text_rva,text,0x60000020),(b'.data',data_rva,bytes(data),0xc0000040),(b'.reloc',reloc_rva,reloc,0x42000040)]
    header_len=align(peoff+4+20+240+40*len(section_blobs),512)
    filehead=struct.pack('<HHIIIHH',0x8664,len(section_blobs),0,0,0,240,0x0022)
    dirs=[(0,0)]*16;dirs[1]=(import_rva,len(imports));dirs[5]=(reloc_rva,len(reloc));dirs[12]=(first_iat,last_iat-first_iat)
    opt=struct.pack('<HBBIIIIIQIIHHHHHHIIIIHHQQQQII',0x20b,1,0,
        align(len(text),512),sum(align(len(b),512) for _,_,b,_ in section_blobs[1:]),0,
        text_rva+syms['entry'],text_rva,0x140000000,4096,512,6,0,0,0,6,0,0,
        align(reloc_rva+len(reloc),4096),header_len,0,2,0x8160,0x100000,0x10000,0x100000,0x10000,0,16)
    opt+=b''.join(struct.pack('<II',*v) for v in dirs)
    assert len(opt)==240
    headers=bytearray(dos+b'PE\0\0'+filehead+opt);offset=header_len;body=bytearray()
    for name,rva,blob,characteristics in section_blobs:
        n=align(len(blob),512)
        headers+=struct.pack('<8sIIIIIIHHI',name,len(blob),rva,n,offset,0,0,0,0,characteristics)
        body+=blob+b'\0'*(n-len(blob));offset+=n
    assert len(headers)<=header_len
    return bytes(headers)+bytes(header_len-len(headers))+body

BOOTSTRAP=r"""
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.IO.Compression.FileSystem
$stage=Join-Path $env:TEMP ('CourseFlow-Setup-'+[Guid]::NewGuid().ToString('N'))
try {
 New-Item -ItemType Directory -Path $stage | Out-Null
 $self=$env:COURSEFLOW_SELF
 $inputStream=[IO.File]::OpenRead($self)
 try {
  if ($inputStream.Length -lt 16) { throw 'Installer is damaged.' }
  [void]$inputStream.Seek(-16,[IO.SeekOrigin]::End)
  $footer=New-Object byte[] 16
  if ($inputStream.Read($footer,0,16) -ne 16) { throw 'Installer is incomplete.' }
  if ([Text.Encoding]::ASCII.GetString($footer,8,8) -ne 'CFW213PK') { throw 'Installer payload is invalid.' }
  $length=[BitConverter]::ToInt64($footer,0)
  if ($length -le 0 -or $length -gt ($inputStream.Length-16)) { throw 'Installer length is invalid.' }
  [void]$inputStream.Seek(-16-$length,[IO.SeekOrigin]::End)
  $zip=Join-Path $stage 'payload.zip'
  $out=[IO.File]::Create($zip)
  try {
    $buf=New-Object byte[] 65536; $remaining=$length
    while ($remaining -gt 0) {
      $n=$inputStream.Read($buf,0,[int][Math]::Min($buf.Length,$remaining))
      if ($n -le 0) { throw 'Installer payload is truncated.' }
      $out.Write($buf,0,$n);$remaining-=$n
    }
  } finally { $out.Dispose() }
 } finally { $inputStream.Dispose() }
 $payload=Join-Path $stage 'payload'
 [IO.Compression.ZipFile]::ExtractToDirectory($zip,$payload)
 & ([scriptblock]::Create([IO.File]::ReadAllText((Join-Path $payload 'setup.ps1')))) $payload
} catch {
 [void][System.Windows.Forms.MessageBox]::Show($_.Exception.Message,'CourseFlow Setup','OK','Error')
 Write-Host $_.Exception.Message
} finally {
 if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Recurse -Force -ErrorAction SilentlyContinue }
}
"""

def run_script(name):
    return f"""$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
try {{
 $base=Split-Path -Parent $env:COURSEFLOW_SELF
 $script=Join-Path $base 'app\\{name}'
 & ([scriptblock]::Create([IO.File]::ReadAllText($script))) $base
}} catch {{ [void][System.Windows.Forms.MessageBox]::Show($_.Exception.Message,'CourseFlow by Avanish','OK','Error') }}
"""

def build(dest):
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
    launcher=build_native(run_script('launch.ps1'))
    uninstaller=build_native(run_script('uninstall.ps1'))
    setup=build_native(BOOTSTRAP,True)
    payload=io.BytesIO()
    with zipfile.ZipFile(payload,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        # Same installed code, icons and fonts as Fedora RPM, based on its spec.
        import re
        src=ROOT/'src'
        for name in re.search(r'^for f in (.+); do$',(src/'courseflow.spec').read_text(),re.M)[1].split():
            z.write(src/name,'app/'+name)
        for path in sorted((src/'uds').iterdir()):
            if path.is_file():z.write(path,'app/uds/'+path.name)
        for p in sorted((src/'icons').glob('*.svg')):
            z.write(p,'app/icons/'+p.name)
        for n in ('runtime.ps1','launch.ps1','uninstall.ps1','windows_entry.py','windows_preflight.py'):
            z.write(HERE/n,'app/'+n)
        z.write(HERE/'setup.ps1','setup.ps1');z.write(HERE/'CourseFlow.ico','CourseFlow.ico')
        z.writestr('CourseFlow.exe',launcher);z.writestr('Uninstall CourseFlow.exe',uninstaller)
    payload=payload.getvalue();out=dest/f'CourseFlow-by-Avanish-{VERSION}-Windows-x64-Setup.exe'
    out.write_bytes(setup+payload+struct.pack('<Q',len(payload))+MAGIC)
    print(out,len(out.read_bytes()),'bytes SHA256',hashlib.sha256(out.read_bytes()).hexdigest())
    return out

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination',nargs='?',default=str(ROOT/'dist'))
    build(parser.parse_args().destination)
