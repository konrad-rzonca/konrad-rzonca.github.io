$ErrorActionPreference = "Stop"

# Set explicitly, because its default has changed across PowerShell 7 releases. When it is on, the
# first harness that exits non-zero stops this script, and the other harnesses never run.
$PSNativeCommandUseErrorActionPreference = $false

# Runs every test-*.js harness in this folder, found by name so a new harness needs no edit here.
# Finding none is a failure: a rename would otherwise leave every hook untested.
$harnesses = @(Get-ChildItem -LiteralPath $PSScriptRoot -Filter "test-*.js" | Sort-Object Name)
if ($harnesses.Count -eq 0) {
    throw "No Node hook harness sits beside this script, so every hook is unverified."
}

# Exit 1 is a failed harness, so a machine without Node ends on 3, with no verdict.
if (-not (Get-Command node -CommandType Application -ErrorAction SilentlyContinue)) {
    Write-Host "node is not on PATH, so no hook harness ran. Install Node.js or put it on PATH, then run again."
    exit 3
}

$failures = 0
foreach ($harness in $harnesses) {
    Write-Host ""
    Write-Host "RUN  $($harness.Name)"
    & node $harness.FullName
    if ($LASTEXITCODE -ne 0) {
        Write-Host "FAIL: $($harness.Name) exited $LASTEXITCODE"
        $failures++
    }
}

if ($failures -ne 0) {
    throw "$failures hook harnesses failed."
}

Write-Host ""
Write-Host "PASS: hook policy checks succeeded."
