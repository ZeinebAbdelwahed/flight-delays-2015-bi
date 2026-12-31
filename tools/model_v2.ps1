# Adds the v2 columns and measures to the model of an open Power BI Desktop file (idempotent).
param([Parameter(Mandatory)][int]$Port,[Parameter(Mandatory)][string]$TomDir,[string]$ExportTo,[switch]$ReloadPredictions)
$ErrorActionPreference='Stop'
Add-Type -Path "$TomDir\Microsoft.AnalysisServices.Core.dll"; Add-Type -Path "$TomDir\Microsoft.AnalysisServices.Tabular.dll"
$srv=New-Object Microsoft.AnalysisServices.Tabular.Server; $srv.Connect("Data Source=localhost:$Port")
$model=$srv.Databases[0].Model; $fact=$model.Tables['flights_dw fact_flight_performance']
function Set-Meas($n,$e,$f,$d,$folder){
  $x=$fact.Measures.Find($n); if(-not $x){$x=New-Object Microsoft.AnalysisServices.Tabular.Measure;$x.Name=$n;$x.LineageTag=[guid]::NewGuid().ToString();$fact.Measures.Add($x)}
  $x.Expression=$e; if($f){$x.FormatString=$f}; $x.Description=$d; if($folder){$x.DisplayFolder=$folder}
}
function Set-Col($n,$e,$t,$hidden,$d,$tbl=$fact){
  $c=$tbl.Columns.Find($n); if(-not $c){$c=New-Object Microsoft.AnalysisServices.Tabular.CalculatedColumn;$c.Name=$n;$c.LineageTag=[guid]::NewGuid().ToString();$tbl.Columns.Add($c)}
  $c.Expression=$e;$c.DataType=$t;$c.IsHidden=$hidden;$c.SummarizeBy='None';$c.Description=$d; return $c
}
$F="'flights_dw fact_flight_performance'"; $D="'flights_dw dim_date'"
$t=Set-Col 'Tranche retard' "SWITCH(TRUE(), $F[is_diverted] || ISBLANK($F[arrival_delay]), ""Dérouté"", $F[arrival_delay] < 0, ""En avance"", $F[arrival_delay] < 15, ""0-15 min"", $F[arrival_delay] < 30, ""15-30 min"", $F[arrival_delay] < 60, ""30-60 min"", ""60+ min"")" 'String' $false "Tranche de retard à l'arrivée (borne basse incluse : 15 min = 15-30, comme is_delayed_15)"
$o=Set-Col 'Tranche retard ordre' "SWITCH(TRUE(), $F[is_diverted] || ISBLANK($F[arrival_delay]), 6, $F[arrival_delay] < 0, 1, $F[arrival_delay] < 15, 2, $F[arrival_delay] < 30, 3, $F[arrival_delay] < 60, 4, 5)" 'Int64' $true 'Ordre de tri de Tranche retard'
$t.SortByColumn=$o
$old=$fact.Columns.Find('Route'); if($old){[void]$fact.Columns.Remove($old)}  # replaced by the table Routes

# Delay causes: Météo + Sécurité = Autres, same grouping and colours on every page
$C="'flights_dw dim_delay_cause'"; $dim=$model.Tables['flights_dw dim_delay_cause']
$g=Set-Col 'Cause groupée' "IF($C[delay_cause_name] IN {""Météo"", ""Sécurité""}, ""Autres"", $C[delay_cause_name])" 'String' $false 'Cause de retard, Météo et Sécurité regroupées dans Autres' $dim
$go=Set-Col 'Cause groupée ordre' "SWITCH($C[delay_cause_name], ""Avion en retard"", 1, ""Compagnie"", 2, ""Système aérien"", 3, ""Météo"", 4, ""Sécurité"", 4, 9)" 'Int64' $true 'Ordre de tri de Cause groupée' $dim
$g.SortByColumn=$go
# Steps of the waterfall: one row per step and cause; Total covers every cause
$cas=$model.Tables.Find('Cascade causes')
if(-not $cas){
  $T='Microsoft.AnalysisServices.Tabular'
  $cas=New-Object "$T.Table"; $cas.Name='Cascade causes'; $cas.LineageTag=[guid]::NewGuid().ToString(); $cas.IsHidden=$true; $cas.Description='Étapes de la cascade des minutes de retard (page Delay)'
  $pt=New-Object "$T.Partition"; $pt.Name='Cascade causes'; $pt.Mode='Import'; $src=New-Object "$T.CalculatedPartitionSource"
  $src.Expression="VAR c = SELECTCOLUMNS(FILTER($C, $C[Cause groupée ordre] < 9), ""Étape"", $C[Cause groupée], ""Ordre"", $C[Cause groupée ordre], ""Clé cause"", $C[delay_cause_key]) RETURN UNION(c, SELECTCOLUMNS(c, ""Étape"", ""Total"", ""Ordre"", 5, ""Clé cause"", [Clé cause]))"
  $pt.Source=$src; $cas.Partitions.Add($pt)
  foreach($x in @('Étape','String'),@('Ordre','Int64'),@('Clé cause','Int64')){ $cc=New-Object "$T.CalculatedTableColumn"; $cc.Name=$x[0]; $cc.SourceColumn="[$($x[0])]"; $cc.DataType=$x[1]; $cc.SummarizeBy='None'; $cc.LineageTag=[guid]::NewGuid().ToString(); $cas.Columns.Add($cc) }
  $cas.Columns['Étape'].SortByColumn=$cas.Columns['Ordre']; $model.Tables.Add($cas)
  $rel=New-Object "$T.SingleColumnRelationship"; $rel.Name=[guid]::NewGuid().ToString(); $rel.FromColumn=$cas.Columns['Clé cause']; $rel.ToColumn=$dim.Columns['delay_cause_key']
  $rel.FromCardinality='Many'; $rel.ToCardinality='One'; $rel.CrossFilteringBehavior='BothDirections'; $model.Relationships.Add($rel)
}
$prev="VAR d = CALCULATE(MAX($D[full_date]), $F) VAR fin = EOMONTH(d, -1) VAR deb = EOMONTH(d, -2) RETURN CALCULATE({0}, REMOVEFILTERS($D), $D[full_date] > deb && $D[full_date] <= fin)"
$last="VAR d = CALCULATE(MAX($D[full_date]), $F) VAR fin = EOMONTH(d, 0) VAR deb = EOMONTH(d, -1) RETURN CALCULATE({0}, REMOVEFILTERS($D), $D[full_date] > deb && $D[full_date] <= fin)"
$p='0.0%;-0.0%;0.0%'
Set-Meas 'Objectif ponctualité' '0.80' '0%' 'Objectif de ponctualité (80 %)'
Set-Meas 'Ponctualité M-1' ($prev -f '[On-Time %]') $p 'On-Time % du mois précédant le dernier mois affiché'
Set-Meas 'Ponctualité dernier mois' ($last -f '[On-Time %]') $p 'On-Time % du dernier mois affiché' 'Mois vs M-1'
Set-Meas 'Variation ponctualité' 'VAR p = [Ponctualité M-1] RETURN IF(NOT ISBLANK(p), [Ponctualité dernier mois] - p)' '+0.0%;-0.0%;0.0%' 'Dernier mois affiché moins mois précédent, en points de pourcentage'
Set-Meas 'Variation vols' ("VAR a = $($last -f '[Total Flights]') VAR b = $($prev -f '[Total Flights]') RETURN IF(NOT ISBLANK(b), DIVIDE(a - b, b))" ) '+0.0%;-0.0%;0.0%' 'Variation relative du nombre de vols vs mois précédent' 'Mois vs M-1'
Set-Meas 'Variation retard arrivée' ("VAR a = $($last -f '[Avg Arrival Delay]') VAR b = $($prev -f '[Avg Arrival Delay]') RETURN IF(NOT ISBLANK(b), a - b)") '+0.0;-0.0;0.0' 'Variation du retard moyen arrivée (min) vs mois précédent' 'Mois vs M-1'
Set-Meas 'Variation annulation' ("VAR a = $($last -f '[Cancel Rate %]') VAR b = $($prev -f '[Cancel Rate %]') RETURN IF(NOT ISBLANK(b), a - b)") '+0.00%;-0.00%;0.00%' "Variation du taux d'annulation (points) vs mois précédent" 'Mois vs M-1'
$lbl="VAR d = CALCULATE(MAX($D[full_date]), $F) VAR v = {0} RETURN IF(ISBLANK(v), ""pas de mois précédent"", IF(v > 0, ""▲ "", IF(v < 0, ""▼ "", ""= "")) & {1} & "" vs "" & FORMAT(EOMONTH(d, -1), ""mmm""))"
Set-Meas 'Libellé var vols' ($lbl -f '[Variation vols]','FORMAT(ABS(v), "0.0%")') $null 'Texte de variation' 'Mois vs M-1'
Set-Meas 'Libellé var ponctualité' ($lbl -f '[Variation ponctualité]','FORMAT(ABS(v) * 100, "0.0") & " pts"') $null 'Texte de variation' 'Mois vs M-1'
Set-Meas 'Libellé var retard' ($lbl -f '[Variation retard arrivée]','FORMAT(ABS(v), "0.0") & " min"') $null 'Texte de variation' 'Mois vs M-1'
Set-Meas 'Libellé var annulation' ($lbl -f '[Variation annulation]','FORMAT(ABS(v) * 100, "0.00") & " pt"') $null 'Texte de variation' 'Mois vs M-1'
Set-Meas 'Couleur var ponctualité' 'IF([Variation ponctualité] < 0, "#C00000", "#1F3A5F")' $null 'Rouge si dégradation' 'Mois vs M-1'
Set-Meas 'Couleur var retard' 'IF([Variation retard arrivée] > 0, "#C00000", "#1F3A5F")' $null 'Rouge si dégradation' 'Mois vs M-1'
Set-Meas 'Couleur var annulation' 'IF([Variation annulation] > 0, "#C00000", "#1F3A5F")' $null 'Rouge si dégradation' 'Mois vs M-1'
Set-Meas 'Vols programmés' '[Total Flights] + [Cancelled Flights]' '#,0' 'Vols opérés + annulés' 'Entonnoir'
Set-Meas 'Vols non déroutés' '[Total Flights] - [Diverted Flights]' '#,0' 'Vols opérés arrivés à destination' 'Entonnoir'
Set-Meas "Vols à l'heure" "CALCULATE(COUNTROWS($F), $F[is_on_time] = TRUE())" '#,0' 'Arrivée avec moins de 15 min de retard' 'Entonnoir'
Set-Meas 'Couleur ponctualité' 'VAR p = [On-Time %] RETURN SWITCH(TRUE(), ISBLANK(p), BLANK(), p >= 0.85, "#1F3A5F", p >= 0.80, "#6F93B8", p >= 0.75, "#E08A8A", "#C00000")' $null 'Couleur par palier : 85 % et plus, 80-85, 75-80, moins de 75' 'Helpers'
Set-Meas 'Libellé minutes retard' 'VAR m = [Total Delay Minutes] RETURN IF(m >= 1000000, FORMAT(m / 1000000, "0.0") & " M min", FORMAT(m / 1000, "#,0") & " k min")' $null 'Total des minutes de retard, texte court' 'Helpers'
Set-Meas 'Texte causes principales' "VAR s = ADDCOLUMNS(VALUES('flights_dw dim_delay_cause'[Cause groupée]), ""@m"", [Total Delay Minutes]) VAR tot = SUMX(s, [@m]) RETURN CONCATENATEX(TOPN(2, s, [@m], DESC), 'flights_dw dim_delay_cause'[Cause groupée] & "" ("" & FORMAT(DIVIDE([@m], tot), ""0.0%"") & "")"", "" + "", [@m], DESC)" $null 'Deux premières causes de retard et leur part' 'Helpers'
$mth="VAR s = ADDCOLUMNS(FILTER(VALUES($D[month_name]), [Total Flights] > 0), ""@p"", [On-Time %]) VAR t = TOPN(1, s, [@p], {0}) RETURN CONCATENATEX(t, $D[month_name] & "" ("" & FORMAT([@p], ""0.0%"") & "")"", "", "")"
Set-Meas 'Texte meilleur mois' ($mth -f 'DESC') $null 'Mois le plus ponctuel' 'Helpers'
Set-Meas 'Texte pire mois' ($mth -f 'ASC') $null 'Mois le moins ponctuel' 'Helpers'
$al="VAR s = ADDCOLUMNS(FILTER(VALUES('flights_dw dim_airline'[airline_name]), [Total Flights] > 0), ""@d"", [Avg Arrival Delay]) RETURN CONCATENATEX(TOPN(1, s, [@d], DESC), 'flights_dw dim_airline'[airline_name] & "" ("" & FORMAT([@d], ""0.0"") & "" min)"", "", "")"
Set-Meas 'Texte compagnie la plus en retard' $al $null 'Compagnie au retard moyen arrivée le plus élevé' 'Helpers'
# BTS definition: on time + late + cancelled + diverted = 100 % of scheduled flights
Set-Meas 'On-Time %' "DIVIDE([Vols à l'heure], [Vols programmés])" $p "Définition BTS : vols à l'heure / vols programmés (opérés + annulés). Annulés et déroutés comptent comme non ponctuels."
Set-Meas 'Delay Rate %' "DIVIDE([Delayed Flights], [Vols programmés])" $p "Définition BTS : vols en retard de 15 min ou plus / vols programmés (opérés + annulés)"
Set-Meas 'Diverted Rate %' "DIVIDE([Diverted Flights], [Vols programmés])" $p "Vols déroutés / vols programmés"
Set-Meas 'Ponctualité des vols arrivés' "DIVIDE([Vols à l'heure], [Vols non déroutés])" $p "Indicateur secondaire : vols à l'heure / vols opérés non déroutés" 'Vols arrivés'
Set-Meas 'Taux de retard des vols arrivés' "DIVIDE([Delayed Flights], [Vols non déroutés])" $p "Indicateur secondaire : vols en retard de 15 min ou plus / vols opérés non déroutés" 'Vols arrivés'
Set-Meas 'Sous-titre vols arrivés' '"en % des " & FORMAT([Vols non déroutés], "#,0") & " vols arrivés (non déroutés)"' $null 'Dénominateur affiché en sous-titre' 'Vols arrivés'
$fm='IF([@v] >= 1000000, FORMAT([@v] / 1000000, "0.00") & " M min", FORMAT([@v] / 1000, "#,0") & " k min")'
$tm="VAR s = ADDCOLUMNS(FILTER(VALUES({0}), [Total Delay Minutes] > 0), ""@v"", [Total Delay Minutes]) RETURN CONCATENATEX(TOPN(1, s, [@v], {1}), {0} & "" ("" & $fm & "")"", "", "")"
Set-Meas 'Texte mois le plus de retard' ($tm -f "$D[month_name]",'DESC') $null 'Mois qui cumule le plus de minutes de retard' 'Helpers'
Set-Meas 'Texte mois le moins de retard' ($tm -f "$D[month_name]",'ASC') $null 'Mois qui cumule le moins de minutes de retard' 'Helpers'
Set-Meas 'Texte aéroport minutes de retard' ($tm -f "'flights_dw dim_airport'[airport_code]",'DESC') $null "Aéroport d'origine qui cumule le plus de minutes de retard" 'Helpers'
Set-Meas 'Texte heure minutes par vol' "VAR s = ADDCOLUMNS(FILTER(VALUES('flights_dw dim_time'[hour]), [Total Flights] >= CALCULATE([Total Flights], ALLSELECTED()) * 0.0035), ""@v"", [Delay Minutes per Flight]) RETURN CONCATENATEX(TOPN(1, s, [@v], DESC), 'flights_dw dim_time'[hour] & "":00 ("" & FORMAT([@v], ""0.0"") & "" min par vol)"", "", "")" $null 'Heure prévue avec le plus de minutes de retard par vol' 'Helpers'
$rank="VAR s = ADDCOLUMNS(FILTER(VALUES({0}), [Total Flights] >= {1}), ""@v"", {2}) RETURN CONCATENATEX(TOPN(1, s, [@v], {3}), {0} & "" ("" & FORMAT([@v], ""{4}"") & ""{5})"", "", "")"
$big="CALCULATE([Total Flights], ALLSELECTED()) * 0.0035"
$an="'flights_dw dim_airline'[airline_name]"; $ac="'flights_dw dim_airport'[airport_code]"
Set-Meas 'Texte compagnie la plus ponctuelle' ($rank -f $an,'1','[On-Time %]','DESC','0.0%','') $null 'Compagnie au meilleur taux de ponctualité' 'Helpers'
Set-Meas 'Texte compagnie la moins ponctuelle' ($rank -f $an,'1','[On-Time %]','ASC','0.0%','') $null 'Compagnie au plus faible taux de ponctualité' 'Helpers'
Set-Meas 'Texte aéroport le moins ponctuel' ($rank -f $ac,$big,'[On-Time %]','ASC','0.0%','') $null 'Parmi les aéroports qui pèsent au moins 0,35 % des vols affichés' 'Helpers'
Set-Meas 'Texte taxi-out le plus long' ($rank -f $ac,$big,'[Avg Taxi Out]','DESC','0.0',' min') $null 'Parmi les aéroports qui pèsent au moins 0,35 % des vols affichés' 'Helpers'
Set-Meas 'Texte heure la plus en retard' "VAR s = ADDCOLUMNS(FILTER(VALUES('flights_dw dim_time'[hour]), [Total Flights] >= $big), ""@v"", [Avg Departure Delay]) RETURN CONCATENATEX(TOPN(1, s, [@v], DESC), 'flights_dw dim_time'[hour] & "":00 ("" & FORMAT([@v], ""0.0"") & "" min)"", "", "")" $null 'Heure de départ prévue au retard moyen le plus élevé' 'Helpers'
$old=$fact.Columns.Find('Statut arrivée'); if($old){[void]$fact.Columns.Remove($old)}
Set-Meas 'Part des vols' "DIVIDE([Total Flights], CALCULATE([Total Flights], ALLSELECTED('flights_dw dim_airline')))" $p 'Part de chaque compagnie dans les vols affichés'
Set-Meas 'Icône ponctualité' 'VAR p = [On-Time %] RETURN SWITCH(TRUE(), ISBLANK(p), BLANK(), p >= [Objectif ponctualité], "CircleHigh", p >= [Objectif ponctualité] - 0.05, "CircleMedium", "CircleLow")' $null 'Vert : objectif atteint ; orange : moins de 5 points sous objectif ; rouge : au-delà' 'Helpers'
Set-Meas 'Cascade base' "VAR o = MAX('Cascade causes'[Ordre]) RETURN IF(o < 5 && [Total Delay Minutes] > 0, CALCULATE([Total Delay Minutes], FILTER(ALL('Cascade causes'), 'Cascade causes'[Ordre] < o)) + 0)" '#,0' 'Partie invisible sous chaque barre de la cascade' 'Causes'
$k=0; foreach($n in 'Avion en retard','Compagnie','Système aérien','Autres','Total'){ $k++; Set-Meas "Cascade $n" "IF(MAX('Cascade causes'[Ordre]) = $k, [Total Delay Minutes])" '#,0' "Barre $n de la cascade (une mesure par barre pour fixer sa couleur)" 'Causes' }
foreach($n in 'Étiquette cascade','Couleur cascade','Étiquette part cause','Sous-titre carte de chaleur','Minutes de retard par vol (couleur)'){ $old=$fact.Measures.Find($n); if($old){[void]$fact.Measures.Remove($old)} }
Set-Meas 'Part de la cause' "DIVIDE([Total Delay Minutes], CALCULATE([Total Delay Minutes], ALLSELECTED($C)))" $p 'Part de la cause dans les minutes de retard affichées' 'Causes'
# --- Cancellations (page Annulations)
$R="'flights_dw dim_cancel_reason'"; $rd=$model.Tables['flights_dw dim_cancel_reason']
$mo=Set-Col 'Motif' "IF($R[cancel_reason_code] = ""C"", ""Système aérien"", $R[cancel_reason_name])" 'String' $false "Motif d'annulation, mêmes noms que les causes de retard" $rd
$moo=Set-Col 'Motif ordre' "SWITCH($R[cancel_reason_code], ""B"", 1, ""A"", 2, ""C"", 3, ""D"", 4, 9)" 'Int64' $true 'Ordre de tri de Motif' $rd
$mo.SortByColumn=$moo
Set-Meas "Taux d'annulation par motif" "DIVIDE([Cancelled Flights], [Total Flights] + CALCULATE([Cancelled Flights], REMOVEFILTERS($R)))" '0.0%' 'Vols annulés pour ce motif / tous les vols programmés (les motifs s''additionnent)' 'Annulations'
Set-Meas 'Part du motif' "DIVIDE([Cancelled Flights], CALCULATE([Cancelled Flights], ALLSELECTED($R)))" $p 'Part du motif dans les annulations affichées' 'Annulations'
$old=$fact.Measures.Find('Jour exceptionnel'); if($old){[void]$fact.Measures.Remove($old)}
Set-Meas 'Part du motif (anneau)' '[Part du motif]' $null "Part du motif ; le format n'affiche rien sous 0,5 %, pour ne pas étiqueter une part invisible" 'Annulations'
$pm=$fact.Measures['Part du motif (anneau)']; if(-not $pm.FormatStringDefinition){$pm.FormatStringDefinition=New-Object Microsoft.AnalysisServices.Tabular.FormatStringDefinition}
$pm.FormatStringDefinition.Expression='IF([Part du motif] < 0.005, UNICHAR(34) & UNICHAR(34), "0.0%")'
$old=$fact.Measures.Find('Axe vols max'); if($old){[void]$fact.Measures.Remove($old)}
Set-Meas 'Texte Sécurité' "VAR n = CALCULATE([Cancelled Flights], ALLSELECTED($R), $R[Motif] = ""Sécurité"") + 0 VAR t = CALCULATE([Cancelled Flights], ALLSELECTED($R)) RETURN (FORMAT(n, ""#,0"") & "" vols ("" & FORMAT(DIVIDE(n, t), ""0.00%"") & "")"")" $null 'Annulations pour motif de sécurité, trop peu nombreuses pour être visibles sur l''anneau' 'Annulations'
$apc="'flights_dw dim_airport'[airport_code]"
Set-Meas 'Couleur annulations aéroport' "IF(RANKX(ALLSELECTED($apc), [Cancelled Flights], , DESC) <= 5, ""#1F3A5F"", ""#9DB3CA"")" $null 'Foncé : les 5 aéroports qui annulent le plus de vols' 'Annulations'
Set-Meas 'Sous-titre carte annulations' "VAR t = TOPN(5, ADDCOLUMNS(VALUES($apc), ""@v"", [Cancelled Flights]), [@v], DESC) RETURN ""taille = vols annulés · en foncé, les 5 premiers : "" & CONCATENATEX(FILTER(t, [@v] > 0), $apc, "", "", [@v], DESC)" $null 'Sous-titre de la carte des annulations' 'Annulations'
$tx="VAR s = ADDCOLUMNS(FILTER(VALUES({0}), [Vols programmés] > 0), ""@v"", {1}, ""@n"", [Cancelled Flights] + 0, ""@r"", [Cancel Rate %] + 0) RETURN CONCATENATEX(TOPN(1, s, [@v], {2}), {3} & "" ("" & {4} & "")"", "", "")"
$nr='FORMAT([@n], "#,0") & " vols, " & FORMAT([@r], "0.0%")'
Set-Meas 'Texte motif principal' "VAR s = ADDCOLUMNS(VALUES($R[Motif]), ""@v"", [Cancelled Flights]) VAR tot = SUMX(s, [@v]) RETURN CONCATENATEX(TOPN(1, FILTER(s, [@v] > 0), [@v], DESC), $R[Motif] & "" ("" & FORMAT(DIVIDE([@v], tot), ""0.0%"") & "")"", "", "")" $null "Premier motif d'annulation et sa part" 'Annulations'
Set-Meas 'Texte mois le plus annulé' ($tx -f "$D[month_name]",'[Cancelled Flights] + 0','DESC',"$D[month_name]",$nr) $null 'Mois avec le plus d''annulations' 'Annulations'
Set-Meas 'Texte mois le moins annulé' ($tx -f "$D[month_name]",'[Cancelled Flights] + 0','ASC',"$D[month_name]",$nr) $null 'Mois avec le moins d''annulations' 'Annulations'
Set-Meas 'Texte jour le plus annulé' ($tx -f "$D[full_date]",'[Cancelled Flights] + 0','DESC',"FORMAT($D[full_date], ""d mmmm"")",$nr) $null 'Jour avec le plus d''annulations' 'Annulations'
Set-Meas "Texte compagnie taux d'annulation" ($tx -f "'flights_dw dim_airline'[airline_name]",'[Cancel Rate %] + 0','DESC',"'flights_dw dim_airline'[airline_name]",'FORMAT([@r], "0.0%")') $null 'Compagnie au taux d''annulation le plus élevé' 'Annulations'
Set-Meas "Texte aéroport annulations" ($tx -f $apc,'[Cancelled Flights] + 0','DESC',$apc,$nr) $null 'Aéroport d''origine avec le plus d''annulations' 'Annulations'
# --- Routes: one row per origin → destination and per distance band, linked to operated AND cancelled flights
$canc=$model.Tables['flights_dw fact_cancellations']; $K="'flights_dw fact_cancellations'"; $T='Microsoft.AnalysisServices.Tabular'
function Set-Link($name,$from,$to){  # many-to-one relationship, created once
  if(-not ($model.Relationships | ?{$_.FromColumn -eq $from -and $_.ToColumn -eq $to})){
    $r=New-Object "$T.SingleColumnRelationship"; $r.Name=[guid]::NewGuid().ToString(); $r.FromColumn=$from; $r.ToColumn=$to; $r.FromCardinality='Many'; $r.ToCardinality='One'; $model.Relationships.Add($r) } }
function Set-CalcTable($name,$expr,$cols,$desc){
  $x=$model.Tables.Find($name)
  if(-not $x){
    $x=New-Object "$T.Table"; $x.Name=$name; $x.LineageTag=[guid]::NewGuid().ToString(); $x.Description=$desc
    $pt=New-Object "$T.Partition"; $pt.Name=$name; $pt.Mode='Import'; $pt.Source=New-Object "$T.CalculatedPartitionSource"; $x.Partitions.Add($pt)
    foreach($c in $cols){ $cc=New-Object "$T.CalculatedTableColumn"; $cc.Name=$c[0]; $cc.SourceColumn="[$($c[0])]"; $cc.DataType=$c[1]; $cc.IsHidden=$c[2]; $cc.SummarizeBy='None'; $cc.LineageTag=[guid]::NewGuid().ToString(); $x.Columns.Add($cc) }
    $model.Tables.Add($x) }
  $x.Partitions[0].Source.Expression=$expr; return $x }
$km='1.609344'  # distance is stored in miles
foreach($p2 in @($fact,$F),@($canc,$K)){
  [void](Set-Col 'Clé route' "$($p2[1])[origin_airport_key] * 10000 + $($p2[1])[dest_airport_key]" 'Int64' $true 'Aéroport origine * 10000 + aéroport destination' $p2[0])
  [void](Set-Col 'Clé distance' "VAR d = $($p2[1])[distance] * $km RETURN SWITCH(TRUE(), d < 500, 1, d < 1000, 2, d <= 2000, 3, 4)" 'Int64' $true 'Tranche de distance (la distance source est en miles, convertie en km)' $p2[0]) }
$A="'flights_dw dim_airport'"
$look="LOOKUPVALUE($A[{0}], $A[airport_key], {1})"; $ok='INT([Clé route] / 10000)'; $dk='MOD([Clé route], 10000)'
$rt=Set-CalcTable 'Routes' ("VAR k = DISTINCT(UNION(DISTINCT(SELECTCOLUMNS($F, ""Clé route"", $F[Clé route])), DISTINCT(SELECTCOLUMNS($K, ""Clé route"", $K[Clé route])))) RETURN SELECTCOLUMNS(k, ""Clé route"", [Clé route], ""Route"", " + ($look -f 'airport_code',$ok) + " & "" → "" & " + ($look -f 'airport_code',$dk) + ", ""Villes"", " + ($look -f 'city',$ok) + " & "" → "" & " + ($look -f 'city',$dk) + ")") @(@('Clé route','Int64',$true),@('Route','String',$false),@('Villes','String',$false)) 'Une ligne par route (aéroport origine → destination, un seul sens)'
$ds=Set-CalcTable 'Tranches distance' 'DATATABLE("Clé distance", INTEGER, "Distance", STRING, {{1, "< 500 km"}, {2, "500-1000 km"}, {3, "1000-2000 km"}, {4, "> 2000 km"}})' @(@('Clé distance','Int64',$true),@('Distance','String',$false)) 'Tranches de distance de vol en km'
$ds.Columns['Distance'].SortByColumn=$ds.Columns['Clé distance']
foreach($f2 in $fact,$canc){ Set-Link 'r' $f2.Columns['Clé route'] $rt.Columns['Clé route']; Set-Link 'd' $f2.Columns['Clé distance'] $ds.Columns['Clé distance'] }
$g='Routes'
Set-Meas 'Seuil vols route' "VAR part = DIVIDE(CALCULATE([Total Flights], REMOVEFILTERS('Routes'), REMOVEFILTERS('Tranches distance')), CALCULATE([Total Flights], REMOVEFILTERS())) RETURN MAX(20, ROUND(1000 * part, 0))" '#,0' '1 000 vols par an, réduit à proportion des vols affichés quand un filtre est actif, 20 au minimum' $g
Set-Meas 'Route retenue' "IF([Total Flights] >= [Seuil vols route], 1)" '0' '1 si la route atteint le seuil de vols' $g
Set-Meas 'Tri retard route' "IF([Total Flights] >= [Seuil vols route], [Avg Arrival Delay], -9999)" '0.0' 'Classement des routes par retard moyen, routes sous le seuil en dernier' $g
Set-Meas 'Distance moyenne (km)' "AVERAGE($F[distance]) * $km" '#,0' 'Distance de vol en km (source en miles)' $g
Set-Meas 'Nombre de routes' "VAR s = [Seuil vols route] RETURN COUNTROWS(FILTER(VALUES('Routes'[Clé route]), [Total Flights] >= s))" '#,0' 'Routes au-dessus du seuil de vols' $g
$rq="ADDCOLUMNS(FILTER(VALUES('Routes'[Route]), [Total Flights] > 0), ""@v"", [Total Flights])"
$rd2="VAR s = [Seuil vols route] VAR t = TOPN(1, ADDCOLUMNS(FILTER(VALUES('Routes'[Route]), [Total Flights] >= s), ""@v"", [Avg Arrival Delay]), [@v], DESC, 'Routes'[Route], ASC)"
Set-Meas 'Route la plus fréquentée' "VAR t = TOPN(1, $rq, [@v], DESC, 'Routes'[Route], ASC) RETURN CONCATENATEX(t, 'Routes'[Route], "", "")" $null 'Route avec le plus de vols' $g
Set-Meas 'Route la plus en retard' "$rd2 RETURN CONCATENATEX(t, 'Routes'[Route], "", "")" $null 'Route au retard moyen à l''arrivée le plus élevé, au-dessus du seuil' $g
Set-Meas 'Sous-titre nombre de routes' "(""d'au moins "" & FORMAT([Seuil vols route], ""#,0"") & "" vols"")" $null 'Seuil appliqué' $g
Set-Meas 'Sous-titre route fréquentée' "VAR t = TOPN(1, $rq, [@v], DESC, 'Routes'[Route], ASC) RETURN (FORMAT(MAXX(t, [@v]), ""#,0"") & "" vols"")" $null 'Vols de la route la plus fréquentée' $g
Set-Meas 'Sous-titre route en retard' "$rd2 RETURN (FORMAT(MAXX(t, [@v]), ""0.0"") & "" min en moyenne"")" $null 'Retard moyen de la route la plus en retard' $g
Set-Meas 'Sous-titre table routes' "(""top 10 par retard moyen à l'arrivée · routes d'au moins "" & FORMAT([Seuil vols route], ""#,0"") & "" vols"")" $null 'Seuil appliqué au tableau' $g
Set-Meas 'Titre aéroport' "VAR c = SELECTEDVALUE($A[airport_code]) RETURN IF(ISBLANK(c), ""Tous les aéroports"", c & "" · "" & SELECTEDVALUE($A[city]) & "" ("" & SELECTEDVALUE($A[state]) & "")"")" $null 'Titre de l''info-bulle par aéroport' $g
Set-Meas 'Motif principal annulation' "VAR s = ADDCOLUMNS(VALUES($R[Motif]), ""@v"", [Cancelled Flights]) RETURN IF([Cancelled Flights] > 0, CONCATENATEX(TOPN(1, FILTER(s, [@v] > 0), [@v], DESC), $R[Motif], "", ""), ""aucun"")" $null 'Premier motif d''annulation, sans la part' 'Annulations'
# --- Diagnostic: risk index by segment (replaces the key influencers visual, not supported by "Publish to web")
$Z="'Facteurs de risque'"; $TI="'flights_dw dim_time'"; $AI="'flights_dw dim_airline'"; $g='Indice de risque'
$fr=Set-CalcTable 'Facteurs de risque' ("UNION(SELECTCOLUMNS(DISTINCT($TI[period]), ""Facteur"", ""Moment de la journée"", ""Segment"", $TI[period]), SELECTCOLUMNS(CALCULATETABLE(DISTINCT($AI[airline_name]), $AI[airline_key] <> 0), ""Facteur"", ""Compagnie"", ""Segment"", $AI[airline_name]), " +
  "SELECTCOLUMNS(DISTINCT($D[month_name]), ""Facteur"", ""Mois"", ""Segment"", $D[month_name]), SELECTCOLUMNS(DISTINCT($D[day_name]), ""Facteur"", ""Jour de la semaine"", ""Segment"", $D[day_name]))") @(@('Facteur','String',$false),@('Segment','String',$false)) 'Segments comparés à la moyenne : moment de la journée, compagnie, mois, jour de la semaine'
$pick={param($m) "SWITCH(f, ""Moment de la journée"", CALCULATE([$m], KEEPFILTERS($TI[period] = v)), ""Compagnie"", CALCULATE([$m], KEEPFILTERS($AI[airline_name] = v)), ""Mois"", CALCULATE([$m], KEEPFILTERS($D[month_name] = v)), ""Jour de la semaine"", CALCULATE([$m], KEEPFILTERS($D[day_name] = v)))"}
$seg="VAR f = SELECTEDVALUE($Z[Facteur]) VAR v = SELECTEDVALUE($Z[Segment]) RETURN "
Set-Meas 'Vols du groupe' ($seg + (& $pick 'Vols programmés')) '#,0' 'Vols programmés du segment' $g
Set-Meas 'Taux de retard du groupe' ($seg + (& $pick 'Delay Rate %')) $p 'Taux de retard BTS du segment (vols programmés)' $g
Set-Meas 'Indice de risque' 'IF([Vols du groupe] >= 0.01 * [Vols programmés] && [Vols du groupe] < [Vols programmés], DIVIDE([Taux de retard du groupe], [Delay Rate %]))' '0.00' 'Taux de retard BTS du segment / taux de retard BTS global (de la sélection si un filtre est actif). Segments d''au moins 1 % des vols programmés' $g
Set-Meas 'Surplus de risque' 'IF([Indice de risque] > 1, [Indice de risque] - 1)' '+0 %;-0 %;0 %' 'Risque de retard en plus par rapport à la moyenne de la sélection (indice - 1), vide si le segment n''est pas au-dessus de la moyenne' $g
$old=$fact.Measures.Find('Couleur indice de risque'); if($old){[void]$fact.Measures.Remove($old)}  # colours now show the type of factor
# --- Risque de retard: predictions of ml/integrate.py (Oct-Dec), one row per flight; the real outcome comes from the flights table
$PT='flights_dw fact_delay_prediction'; $P1="'$PT'"; $pred=$model.Tables.Find($PT); $loadPred=$false
if(-not $pred){
  $loadPred=$true; $pred=New-Object "$T.Table"; $pred.Name=$PT; $pred.LineageTag=[guid]::NewGuid().ToString(); $pred.Description='Risque de retard prédit avant le départ, vols d''octobre à décembre (ml/integrate.py)'
  $pt2=New-Object "$T.Partition"; $pt2.Name=$PT; $pt2.Mode='Import'; $pt2.Source=New-Object "$T.MPartitionSource"; $pred.Partitions.Add($pt2)
  foreach($c in @('date_key','Int64',$true),@('scheduled_dep_time_key','Int64',$true),@('airline_key','Int64',$true),@('origin_airport_key','Int64',$true),@('dest_airport_key','Int64',$true),@('delay_probability','Double',$true),@('risk_class','String',$false),@('risk_order','Int64',$true),@('is_delayed_15','Int64',$true),@('model_version','String',$true),@('scored_at','DateTime',$true)){
    $cc=New-Object "$T.DataColumn"; $cc.Name=$c[0]; $cc.SourceColumn=$c[0]; $cc.DataType=$c[1]; $cc.IsHidden=$c[2]; $cc.SummarizeBy='None'; $cc.LineageTag=[guid]::NewGuid().ToString(); $pred.Columns.Add($cc) }
  $pred.Columns['risk_class'].SortByColumn=$pred.Columns['risk_order']; $model.Tables.Add($pred)
}
$pred.Partitions[0].Source.Expression=@"
let
  Source = MySQL.Database("localhost:3306", "flights_dw"),
  Predictions = Table.SelectColumns(Source{[Schema = "flights_dw", Item = "fact_delay_prediction"]}[Data], {"flight_id", "date_key", "scheduled_dep_time_key", "airline_key", "origin_airport_key", "dest_airport_key", "delay_probability", "risk_class", "model_version", "scored_at"}),
  Vols = Table.SelectColumns(Table.SelectRows(Source{[Schema = "flights_dw", Item = "fact_flight_performance"]}[Data], each [date_key] >= 20151001), {"flight_id", "is_delayed_15"}),
  Jointure = Table.Join(Predictions, {"flight_id"}, Table.RenameColumns(Vols, {{"flight_id", "vol_id"}}), {"vol_id"}, JoinKind.Inner),
  SansId = Table.RemoveColumns(Jointure, {"flight_id", "vol_id"}),
  Types = Table.TransformColumns(SansId, {{"delay_probability", each Number.Round(Number.From(_), 4), type number}, {"is_delayed_15", each Number.From(_), Int64.Type}}),
  Ordre = Table.AddColumn(Types, "risk_order", each if [risk_class] = "Faible" then 1 else if [risk_class] = "Moyen" then 2 else 3, Int64.Type)
in
  Ordre
"@
$dt=$model.Tables['flights_dw dim_time']; $ap=$model.Tables['flights_dw dim_airport']
Set-Link 'p' $pred.Columns['date_key'] $model.Tables['flights_dw dim_date'].Columns['date_key']
Set-Link 'p' $pred.Columns['scheduled_dep_time_key'] $dt.Columns['time_key']
Set-Link 'p' $pred.Columns['airline_key'] $model.Tables['flights_dw dim_airline'].Columns['airline_key']
Set-Link 'p' $pred.Columns['origin_airport_key'] $ap.Columns['airport_key']
Set-Link 'p' $pred.Columns['dest_airport_key'] $model.Tables['flights_dw dim_airport_dest'].Columns['dest_airport_key']
$g='Risque de retard'
Set-Meas 'Vols évalués' "COUNTROWS($P1)" '#,0' 'Vols d''octobre à décembre dont le risque a été prédit (opérés, non déroutés)' $g
Set-Meas 'Risque prédit moyen' "AVERAGE($P1[delay_probability])" $p 'Probabilité moyenne, prédite avant le départ, d''arriver avec 15 min de retard ou plus' $g
Set-Meas 'Retard observé' "AVERAGE($P1[is_delayed_15])" $p 'Part des vols évalués réellement arrivés avec 15 min de retard ou plus' $g
Set-Meas 'Vols à risque élevé' "CALCULATE([Vols évalués], KEEPFILTERS($P1[risk_class] = ""Élevé""))" '#,0' 'Vols évalués dont le risque prédit atteint 25 %' $g
Set-Meas 'Part des vols évalués' "DIVIDE([Vols évalués], CALCULATE([Vols évalués], ALLSELECTED($P1[risk_class], $P1[risk_order])))" $p 'Part de la classe de risque dans les vols évalués' $g
Set-Meas 'Sous-titre classes de risque' "IF([Vols évalués] > 0, ""risque prédit avant le départ : Faible < 16,7 % · Moyen 16,7 à 25 % · Élevé ≥ 25 %"", ""aucune prédiction pour ce mois : choisissez octobre, novembre ou décembre"")" $null 'Seuils des classes, ou message si le mois filtré n''a pas de prédiction' $g
Set-Meas 'Sous-titre risque élevé' "IF([Vols évalués] > 0, FORMAT(DIVIDE([Vols à risque élevé] + 0, [Vols évalués]), ""0.0%"") & "" des vols"", ""-"")" $null 'Part des vols à risque élevé' $g
Set-Meas 'Aéroport à risque retenu' "VAR a = CALCULATETABLE(ADDCOLUMNS(VALUES($apc), ""@n"", [Vols évalués], ""@r"", [Risque prédit moyen]), ALLSELECTED($A)) VAR gros = TOPN(50, FILTER(a, [@n] > 0), [@n], DESC) VAR t = TOPN(10, gros, [@r], DESC) RETURN IF(SELECTEDVALUE($apc) IN SELECTCOLUMNS(t, ""c"", $apc), 1)" '0' '1 pour les 10 aéroports les plus à risque parmi les 50 plus fréquentés de la sélection' $g
$model.RequestRefresh('Calculate')
$model.SaveChanges() | Out-Null
if($loadPred -or $ReloadPredictions){ $pred.RequestRefresh('Full'); $model.SaveChanges() | Out-Null; "predictions loaded" }  # reads MySQL
$bad=@($fact.Measures | ?{$_.State -ne 'Ready'}) + @($model.Tables | %{$_.Columns} | ?{$_.State -ne 'Ready'}) + @($model.Tables | %{$_.Partitions} | ?{$_.State -ne 'Ready'})
"saved: measures=$($fact.Measures.Count) columns=$($fact.Columns.Count) not-ready=$($bad.Count)"; $bad | %{"$($_.Name): $($_.ErrorMessage)"}
if($ExportTo){ [Microsoft.AnalysisServices.Tabular.TmdlSerializer]::SerializeDatabaseToFolder($srv.Databases[0],$ExportTo); "exported" }
$srv.Disconnect()
