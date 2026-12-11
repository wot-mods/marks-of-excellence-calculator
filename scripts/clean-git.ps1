# Run in PowerShell from the repository root: .\scripts\clean-git.ps1
# Warning: Rewrites main, expires local reflogs and force-pushes all branches to origin.
# Includes staged changes and working-tree changes to tracked files in the new commit.
# Bash can report success after Git errors and deletes .git/refs/original relative to the current directory.

$ErrorActionPreference = 'Stop'
$shellScript = Join-Path $PSScriptRoot 'clean-git.sh'
if ([Environment]::OSVersion.Platform -eq [PlatformID]::Win32NT) {
    $git = (Get-Command git.exe -CommandType Application -TotalCount 1).Source
    $probe = [System.Diagnostics.ProcessStartInfo]::new($git, '--exec-path')
    $probe.UseShellExecute = $false
    $probe.RedirectStandardOutput = $true
    $probe.StandardOutputEncoding = [System.Text.Encoding]::UTF8
    # Resolve the installed Git independently of overrides for Git subcommands.
    $probe.EnvironmentVariables.Remove('GIT_EXEC_PATH')
    $process = [System.Diagnostics.Process]::Start($probe)
    try {
        $gitCore = $process.StandardOutput.ReadToEnd().TrimEnd([char[]]"`r`n")
        $process.WaitForExit()
        if ($process.ExitCode -ne 0 -or -not [System.IO.Path]::IsPathRooted($gitCore) -or
            $gitCore -notmatch '^[^\r\n]*[\\/]libexec[\\/]git-core$') {
            throw 'Could not locate Git for Windows from git.exe.'
        }
    } finally {
        $process.Dispose()
    }

    $gitRoot = [System.IO.Path]::GetFullPath((Join-Path $gitCore '../../..'))
    $bash = Join-Path $gitRoot 'bin/bash.exe'
    if (-not (Test-Path -LiteralPath $bash -PathType Leaf) -or
        -not (Test-Path -LiteralPath (Join-Path $gitRoot 'usr/bin/bash.exe') -PathType Leaf)) {
        throw "Could not find Git for Windows Bash at '$bash'."
    }
    $bashArguments = @('-o', 'igncr', '--', $shellScript.Replace('\', '/'))
} else {
    $bash = (Get-Command bash -CommandType Application -TotalCount 1).Source
    $bashArguments = @('--', $shellScript)
}

$ErrorActionPreference = 'Continue'
$PSNativeCommandUseErrorActionPreference = $false
$global:LASTEXITCODE = $null
& $bash @bashArguments
$bashExitCode = $global:LASTEXITCODE
if ($null -eq $bashExitCode) {
    throw 'Bash did not return an exit code.'
}
exit $bashExitCode
