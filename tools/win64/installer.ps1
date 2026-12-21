param([string]$Output, [string]$Payload)
$Output=[IO.Path]::GetFullPath($Output)
$ErrorActionPreference="Stop"
& "$env:WINDIR/Microsoft.NET/Framework64/v4.0.30319/csc.exe" /nologo /optimize+ /target:winexe /platform:x64 /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll /r:Microsoft.CSharp.dll "/resource:$Payload,game.zip" "/out:$Output" "$PSScriptRoot\Setup.cs"
if ($LASTEXITCODE -ne 0) {throw "Setup compilation failed"}
