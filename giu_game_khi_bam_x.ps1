# Cai mot tac vu Task Scheduler: moi lan Remote Desktop bi ngat (bam X), tu chuyen phien ve man hinh
# console cua VPS bang tscon. Windows khong khoa phien, game van ve hinh, tool van cau.
# Chay 1 lan bang cai_giu_game.bat (tu xin quyen admin). Go bo: cai_giu_game.bat go
param([switch]$Go)
$ten = "AutoCauCa - giu game khi tat Remote Desktop"
if ($Go) {
    Unregister-ScheduledTask -TaskName $ten -Confirm:$false -ErrorAction SilentlyContinue
    Write-Host "Da go tac vu." ; return
}
# Doi 2 giay cho Windows ngat xong, roi dua moi phien co explorer (phien dang nhap cua ban) ve console.
$lenh = 'Start-Sleep 2; Get-Process explorer -ErrorAction SilentlyContinue | ForEach-Object SessionId | Sort-Object -Unique | ForEach-Object { tscon.exe $_ /dest:console }'
$hanh_dong = New-ScheduledTaskAction -Execute "powershell.exe" -Argument "-NoProfile -WindowStyle Hidden -Command `"$lenh`""
# Kich hoat "khi ngat ket noi Remote Desktop" (StateChange 4 = RemoteDisconnect)
$lop = Get-CimClass -Namespace ROOT\Microsoft\Windows\TaskScheduler -ClassName MSFT_TaskSessionStateChangeTrigger
$kich = New-CimInstance -CimClass $lop -ClientOnly
$kich.StateChange = 4
$kich.Enabled = $true
$chay_bang = New-ScheduledTaskPrincipal -UserId "SYSTEM" -LogonType ServiceAccount -RunLevel Highest
$cai_dat = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 2)
Register-ScheduledTask -TaskName $ten -Action $hanh_dong -Trigger $kich -Principal $chay_bang -Settings $cai_dat -Force | Out-Null
Write-Host "Da cai. Tu gio bam X tat Remote Desktop thi game van chay, tool van cau."
