$shell = New-Object -ComObject Shell.Application
$bin = $shell.Namespace(10)
foreach ($item in $bin.Items()) {
    if ($item.Name -like "*curiosity.episode*") {
        Write-Output "$($item.Name) : $($item.ModifyDate)"
    }
}
