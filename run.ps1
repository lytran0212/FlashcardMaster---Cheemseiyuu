<#
Launcher: run the project's `run.py` using the current Python in PATH.
Double-click this script in Explorer to run (you may need to allow script execution or run the included .vbs wrapper).
#>
Push-Location -Path $PSScriptRoot
try {
    $py = 'python'
    & $py -u run.py @Args
} finally {
    Pop-Location
}
