$ErrorActionPreference = 'Stop'

function Invoke-CheckedCommand {
    param([scriptblock]$Command)

    & $Command
    if ($LASTEXITCODE -ne 0) {
        throw "Verification command failed with exit code $LASTEXITCODE."
    }
}

Push-Location "$PSScriptRoot\..\backend"
try {
    Invoke-CheckedCommand { python -m pytest -q }
}
finally {
    Pop-Location
}

Push-Location "$PSScriptRoot\..\frontend"
try {
    Invoke-CheckedCommand { npm.cmd test }
    Invoke-CheckedCommand { npm.cmd run lint }
    Invoke-CheckedCommand { npm.cmd run format:check }
    Invoke-CheckedCommand { npm.cmd run build }
}
finally {
    Pop-Location
}
