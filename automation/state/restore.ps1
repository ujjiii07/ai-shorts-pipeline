$shell = New-Object -ComObject Shell.Application
$bin = $shell.Namespace(10)
foreach ($item in $bin.Items()) {
    if ($item.Name -eq "curiosity.episode.json" -or $item.Name -eq "curiosity.script-review.json" -or $item.Name -eq "curiosity.script-session.json" -or $item.Name -eq "curiosity.critique-r1.json" -or $item.Name -eq "curiosity.critique-r2.json") {
        Write-Output "Restoring: $($item.Name)"
        $item.InvokeVerb("undelete")
    }
}
