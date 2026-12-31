param([Parameter(Mandatory)][string]$Folder,[Parameter(Mandatory)][string]$TomDir)
Add-Type -Path "$TomDir\Microsoft.AnalysisServices.Core.dll"; Add-Type -Path "$TomDir\Microsoft.AnalysisServices.Tabular.dll"
try {
  $db = [Microsoft.AnalysisServices.Tabular.TmdlSerializer]::DeserializeDatabaseFromFolder($Folder)
  $m = $db.Model
  "TMDL OK: tables=$($m.Tables.Count) measures=$(($m.Tables | ForEach-Object { $_.Measures.Count } | Measure-Object -Sum).Sum) relationships=$($m.Relationships.Count) active=$(($m.Relationships | Where-Object IsActive).Count)"
  $m.Relationships | ForEach-Object { "  {0}.{1} -> {2}.{3} active={4}" -f $_.FromTable.Name, $_.FromColumn.Name, $_.ToTable.Name, $_.ToColumn.Name, $_.IsActive } | Sort-Object
} catch { "TMDL ERROR: " + $_.Exception.Message }
