param(
  [string]$BaseUrl = "http://localhost:8000/api/v1",
  [string]$SourceId = "cam_001",
  [string]$SourceName = "Camera 1",
  [string]$SourceType = "rtsp",
  [string]$SourceUri = "rtsp://user:pass@ip/stream",
  [int]$Width = 1280,
  [int]$Height = 720,
  [double]$InputFps = 25,
  [double]$TargetFps = 10,
  [switch]$ResetRules,
  [switch]$StopExistingJobs
)

function Invoke-Json {
  param(
    [string]$Method,
    [string]$Uri,
    [object]$Body = $null
  )
  $json = $null
  if ($Body -ne $null) {
    $json = $Body | ConvertTo-Json -Depth 8
  }
  return Invoke-RestMethod -Method $Method -Uri $Uri -ContentType "application/json" -Body $json -ErrorAction Stop
}

$sourcePayload = @{
  id = $SourceId
  name = $SourceName
  type = $SourceType
  uri = $SourceUri
  width = $Width
  height = $Height
  input_fps = $InputFps
  target_fps = $TargetFps
  frame_skip = 0
  config = @{
    reconnect = @{ enabled = $true; max_retries = 0; base_delay_s = 1.0; max_delay_s = 10.0 }
    ffmpeg = @{ rtsp_transport = "tcp"; timeout_s = 10; extra_args = @() }
  }
}

try {
  Invoke-Json -Method Post -Uri "$BaseUrl/sources" -Body $sourcePayload | Out-Null
  Write-Host "Created source $SourceId"
} catch {
  Write-Host "Source exists, updating..."
  $updatePayload = $sourcePayload
  $updatePayload.Remove("id")
  Invoke-Json -Method Patch -Uri "$BaseUrl/sources/$SourceId" -Body $updatePayload | Out-Null
}

if ($ResetRules) {
  $rules = Invoke-RestMethod -Method Get -Uri "$BaseUrl/rules/$SourceId"
  foreach ($rule in $rules) {
    Invoke-RestMethod -Method Delete -Uri "$BaseUrl/rules/$($rule.id)" | Out-Null
  }
  Write-Host "Reset rules for $SourceId"
}

$lineRule = @{
  id = [guid]::NewGuid().ToString("N")
  source_id = $SourceId
  rule_type = "line"
  enabled = $true
  config = @{
    p1 = @(100, 200)
    p2 = @(900, 200)
    classes = @("car", "bus", "truck", "motorcycle")
  }
}

$roiRule = @{
  id = [guid]::NewGuid().ToString("N")
  source_id = $SourceId
  rule_type = "roi"
  enabled = $true
  config = @{
    polygon = @(@(50, 400), @(300, 400), @(300, 700), @(50, 700))
    classes = @("person")
  }
}

Invoke-Json -Method Post -Uri "$BaseUrl/rules" -Body $lineRule | Out-Null
Invoke-Json -Method Post -Uri "$BaseUrl/rules" -Body $roiRule | Out-Null

if ($StopExistingJobs) {
  $jobs = Invoke-Json -Method Get -Uri "$BaseUrl/jobs?source_id=$SourceId"
  foreach ($job in $jobs) {
    if ($job.status -eq "running") {
      Invoke-Json -Method Post -Uri "$BaseUrl/jobs/$($job.id)/stop" | Out-Null
      Write-Host "Stopped job: $($job.id)"
    }
  }
}

$job = Invoke-Json -Method Post -Uri "$BaseUrl/jobs/start" -Body @{ source_id = $SourceId }
Write-Host "Started job: $($job.id)"
