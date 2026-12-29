# HongrangiCut.exe 만들기. -Test 는 창 시험이 든 HongrangiCutTest.exe 를 만든다.
param([switch]$Test)
$r=$PSScriptRoot; $f="$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319"; $out=if($Test){"$r\HongrangiCutTest.exe"}else{"$r\HongrangiCut.exe"}
$s=if(Test-Path "$r\src"){"$r\src"}else{$r}; $i=if(Test-Path "$r\hongrangi.ico"){"$r\hongrangi.ico"}else{"$r\..\..\hongrangi.ico"}
$src='Core','Mp4','Subs','Fx','Render','Analyze','Ai','Share','Cli','Player','Timeline','Look','Ui' | ForEach-Object {"$s\$_.cs"}; $x=@(); if($Test){$src+="$s\UiTest.cs"; $x=@('/define:UITEST')}
& "$f\csc.exe" /nologo /utf8output /langversion:5 /optimize+ /platform:x64 /target:winexe "/out:$out" "/win32icon:$i" "/resource:$s\ui.xaml,ui.xaml" /lib:"$f\WPF" /r:PresentationCore.dll /r:PresentationFramework.dll /r:WindowsBase.dll /r:System.Xaml.dll /r:System.Web.Extensions.dll /r:System.Web.dll /r:System.Windows.Forms.dll /r:System.Drawing.dll /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll @x @src
exit $LASTEXITCODE
