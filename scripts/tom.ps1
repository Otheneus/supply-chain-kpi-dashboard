# Talk to the Analysis Services engine that Power BI Desktop starts for an open
# PBIP (the same way DAX Studio / Tabular Editor do).
#   tom.ps1 -Port 51354 -Action info                 # tables, measures, errors
#   tom.ps1 -Port 51354 -Action refresh              # full refresh from PostgreSQL
#   tom.ps1 -Port 51354 -Action query -Dax "EVALUATE ..." [-Out file.csv]
# Needs the AMO / ADOMD.NET NuGet packages unpacked under $AmoDir.
param(
    [Parameter(Mandatory)][int]$Port,
    [ValidateSet('info', 'refresh', 'query')][string]$Action = 'info',
    [string]$Dax,
    [string]$DaxFile,
    [string]$Out,
    [string]$AmoDir = "$env:USERPROFILE\tools\amo"
)
$ErrorActionPreference = 'Stop'
Add-Type -Path "$AmoDir\microsoft.analysisservices.retail.amd64\lib\net45\Microsoft.AnalysisServices.Core.dll"
Add-Type -Path "$AmoDir\microsoft.analysisservices.retail.amd64\lib\net45\Microsoft.AnalysisServices.Tabular.dll"
Add-Type -Path "$AmoDir\microsoft.analysisservices.adomdclient.retail.amd64\lib\net45\Microsoft.AnalysisServices.AdomdClient.dll"

$srv = New-Object Microsoft.AnalysisServices.Tabular.Server
$srv.Connect("Data Source=localhost:$Port")
$db = $srv.Databases[0]
$model = $db.Model

switch ($Action) {
    'info' {
        "database: $($db.Name)  compat: $($db.CompatibilityLevel)"
        foreach ($t in $model.Tables) {
            $rows = ''
            "{0,-22} cols={1,-3} measures={2,-3} partitions={3} state={4}" -f $t.Name, $t.Columns.Count, $t.Measures.Count, $t.Partitions.Count, ($t.Partitions | ForEach-Object { $_.State }) -join ','
            foreach ($p in $t.Partitions) { if ($p.ErrorMessage) { "   PARTITION ERROR: $($p.ErrorMessage)" } }
            foreach ($m in $t.Measures) { if ($m.ErrorMessage) { "   MEASURE ERROR [$($m.Name)]: $($m.ErrorMessage)" } }
            foreach ($c in $t.Columns) { if ($c.ErrorMessage) { "   COLUMN ERROR [$($c.Name)]: $($c.ErrorMessage)" } }
        }
        "relationships: $($model.Relationships.Count)"
        foreach ($r in $model.Relationships) { if ($r.State -ne 'Ready') { "   REL $($r.Name) state=$($r.State)" } }
    }
    'refresh' {
        $model.RequestRefresh([Microsoft.AnalysisServices.Tabular.RefreshType]::Full)
        $res = $model.SaveChanges()
        "refreshed"
        foreach ($t in $model.Tables) { "{0,-22} {1}" -f $t.Name, (($t.Partitions | ForEach-Object { $_.State }) -join ',') }
    }
    'query' {
        if ($DaxFile) { $Dax = Get-Content -Raw $DaxFile }
        $con = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$Port")
        $con.Open()
        $cmd = $con.CreateCommand(); $cmd.CommandText = $Dax
        $rd = $cmd.ExecuteReader()
        $names = 0..($rd.FieldCount - 1) | ForEach-Object { $rd.GetName($_) -replace '^.*\[(.*)\]$', '$1' }
        $lines = @($names -join ',')
        while ($rd.Read()) {
            $vals = 0..($rd.FieldCount - 1) | ForEach-Object {
                $v = $rd.GetValue($_)
                if ($v -is [double] -or $v -is [decimal]) { [string]::Format([Globalization.CultureInfo]::InvariantCulture, '{0}', $v) }
                elseif ($v -is [datetime]) { $v.ToString('yyyy-MM-dd') }
                else { "$v" -replace ',', ';' }
            }
            $lines += ($vals -join ',')
        }
        $rd.Close(); $con.Close()
        if ($Out) { $lines | Set-Content -Encoding utf8 $Out; "wrote $($lines.Count - 1) rows to $Out" } else { $lines }
    }
}
$srv.Disconnect()
