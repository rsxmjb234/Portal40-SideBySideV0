# Rebuild the demo site and (re)deploy it to AWS Amplify in one step.
# If CCD/TRN/LAB data is >5 days old, refreshes from Athena first (needs PDR profile).
# Usage: powershell -ExecutionPolicy Bypass -File .\deploy_amplify.ps1
#        powershell -ExecutionPolicy Bypass -File .\deploy_amplify.ps1 -SkipRefresh
param(
  [string]$AppId = 'd3pz3oj6iuj9t4',
  [string]$ProfileName = '304507007699_AWSPowerUserAccess',
  [string]$PdrProfile = '220065406231_pdr-nyec-program-team-PROD',
  [switch]$SkipRefresh
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

# ---- Check if inventory data needs refreshing ----
if (-not $SkipRefresh) {
  $jsonFile = 'SQLExamples\reportonhospitals.json'
  $stale = $false
  if (Test-Path $jsonFile) {
    $age = (Get-Date) - (Get-Item $jsonFile).LastWriteTime
    if ($age.TotalDays -gt 5) {
      Write-Host "Inventory data is $([math]::Round($age.TotalDays,1)) days old - refreshing..." -ForegroundColor Yellow
      $stale = $true
    } else {
      Write-Host "Inventory data is $([math]::Round($age.TotalDays,1)) days old - fresh enough." -ForegroundColor Green
    }
  } else {
    Write-Host "No inventory data found - refreshing..." -ForegroundColor Yellow
    $stale = $true
  }

  if ($stale) {
    $pdrCheck = (aws sts get-caller-identity --profile $PdrProfile --output text 2>&1) | Out-String
    if ($pdrCheck -match '220065406231') {
      Write-Host "Refreshing from Athena + S3..."
      python _refresh_inventory.py $PdrProfile
      if ($LASTEXITCODE -ne 0) {
        Write-Host "Refresh failed - continuing with stale data." -ForegroundColor Yellow
      }
    } else {
      Write-Host "PDR profile not available - skipping refresh. Run aws-login.bat with PDR keys first." -ForegroundColor Yellow
    }
  }
}

# ---- Build reports and HTML ----
Write-Host "Building reports..."
$ErrorActionPreference = 'Continue'
python build_reports.py 2>$null
python build_home.py 2>$null
$ErrorActionPreference = 'Stop'

# ---- Deploy ----
Write-Host "Deploying to Amplify..."
Remove-Item _site, site.zip -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory _site | Out-Null
Copy-Item index.html, HixnyEmulator.html, HEALTHeLINKEmulator.html, HealthixEmulator.html, HealtheConnectionsEmulator.html, BronxEmulator.html, hosp_data.js, nonhosp_data.js, adt_data.js, vol_data.js, mapping_data.js, access_log_data.js _site\
if (Test-Path downloads) { Copy-Item downloads _site\downloads -Recurse }
Compress-Archive -Path _site\* -DestinationPath site.zip -Force

$dep = aws amplify create-deployment --app-id $AppId --branch-name main --profile $ProfileName --output json | ConvertFrom-Json
Invoke-WebRequest -Method Put -Uri $dep.zipUploadUrl -InFile site.zip -ContentType "application/zip" -UseBasicParsing | Out-Null
aws amplify start-deployment --app-id $AppId --branch-name main --job-id $dep.jobId --profile $ProfileName | Out-Null

do {
  Start-Sleep 5
  $s = aws amplify get-job --app-id $AppId --branch-name main --job-id $dep.jobId --profile $ProfileName --query "job.summary.status" --output text
} while ($s -notin 'SUCCEED', 'FAILED', 'CANCELLED')

Write-Host "Deploy $s  ->  https://main.$AppId.amplifyapp.com"
