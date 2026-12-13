param([int]$ProcId, [string]$Out, [int]$W = 1920, [int]$H = 1080, [switch]$NoResize, [switch]$Screen)
# 지정한 프로세스(이 세션이 띄운 것)의 주 창을 앞으로 가져와 크기를 맞추고 화면에서 캡처한다.
Add-Type -AssemblyName System.Drawing
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class W32 {
  [DllImport("user32.dll")] public static extern bool SetForegroundWindow(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
  [DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr a, int x, int y, int cx, int cy, uint f);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr hdc, uint f);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
}
"@
[W32]::SetProcessDPIAware() | Out-Null
$p = Get-Process -Id $ProcId -ErrorAction Stop
$h = $p.MainWindowHandle
if ($h -eq [IntPtr]::Zero) { throw "no main window for $ProcId" }
[W32]::ShowWindow($h, 9) | Out-Null                                                  # SW_RESTORE
if (-not $NoResize) {
  [W32]::SetWindowPos($h, [IntPtr]::Zero, 40, 40, $W, $H, 0x0040) | Out-Null         # 주 화면으로 옮긴 뒤
  Start-Sleep -Milliseconds 500
  [W32]::ShowWindow($h, 3) | Out-Null                                                # SW_MAXIMIZE
}
[W32]::SetForegroundWindow($h) | Out-Null
Start-Sleep -Milliseconds 2500
$r = New-Object W32+RECT
[W32]::GetWindowRect($h, [ref]$r) | Out-Null
if ($Screen) {                                   # 주 화면의 작업 영역(작업 표시줄 제외) 전체
  Add-Type -AssemblyName System.Windows.Forms
  $wa = [System.Windows.Forms.Screen]::PrimaryScreen.WorkingArea
  $r.L = $wa.Left; $r.T = $wa.Top; $r.R = $wa.Right; $r.B = $wa.Bottom
}
$w = $r.R - $r.L; $hh = $r.B - $r.T
$bmp = New-Object System.Drawing.Bitmap $w, $hh
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($r.L, $r.T, 0, 0, $bmp.Size)
$g.Dispose()
$bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
$bmp.Dispose()
"saved $Out ${w}x${hh}"
