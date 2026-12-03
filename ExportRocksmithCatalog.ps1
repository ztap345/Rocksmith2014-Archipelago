#Requires -Version 7.0
<#
.SYNOPSIS
Exports local song metadata without modifying game files or starting Rocksmith.
.DESCRIPTION
Uses the existing RSMods GUI parser to inflate manifest JSON in memory. Audio,
charts, artwork, and gameplay assets are not exported. Missing manifest fields
remain null. Catalogs are local artifacts; keep them outside source commits.
.EXAMPLE
./ExportRocksmithCatalog.ps1 -GameDirectory 'G:/SteamLibrary/steamapps/common/Rocksmith2014' -OutputPath '../catalog-tests/local-catalog.json'
.EXAMPLE
./ExportRocksmithCatalog.ps1 -GameDirectory 'G:/SteamLibrary/steamapps/common/Rocksmith2014' -OutputPath '../catalog-tests/sample.json' -Archive @('songs.psarc','dlc/skid18an_p.psarc')
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$GameDirectory,
    [Parameter(Mandatory)][string]$OutputPath,
    [string]$ParserDirectory = (Join-Path $PSScriptRoot '../RSMods/GUI/Lib'),
    [string[]]$Archive,
    [switch]$HashArchives,
    [switch]$Overwrite
)

$ErrorActionPreference = 'Stop'

function Get-Field([System.Collections.IDictionary]$Map, [string]$Name) {
    if ($null -eq $Map) { return $null }
    if ($Map.Contains($Name)) { return $Map[$Name] }
    foreach ($key in $Map.Keys) {
        if ([string]::Equals($key, $Name, [StringComparison]::OrdinalIgnoreCase)) { return $Map[$key] }
    }
    return $null
}

$gameRoot = (Resolve-Path -LiteralPath $GameDirectory).Path.TrimEnd('\', '/')
$outputFile = [IO.Path]::GetFullPath($OutputPath)
if ([IO.Path]::GetExtension($outputFile) -ne '.json') { throw 'OutputPath must be a JSON file.' }
if ($outputFile.StartsWith($gameRoot + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Write the catalog outside the game installation.'
}
if ((Test-Path -LiteralPath $outputFile) -and !$Overwrite) { throw 'Output exists. Use -Overwrite to replace it.' }
$parserRoot = (Resolve-Path -LiteralPath $ParserDirectory).Path
$parserFile = Join-Path $parserRoot 'Rocksmith2014PsarcLib.dll'
[void][Reflection.Assembly]::LoadFrom((Join-Path $parserRoot 'Newtonsoft.Json.dll'))
$parserAssembly = [Reflection.Assembly]::LoadFrom($parserFile)
$constructor = $parserAssembly.GetType('Rocksmith2014PsarcLib.Psarc.PsarcFile').GetConstructor([type[]]@([string]))

if ($Archive) {
    $archiveFiles = foreach ($relativePath in $Archive) {
        $fullPath = [IO.Path]::GetFullPath((Join-Path $gameRoot $relativePath))
        if (!$fullPath.StartsWith($gameRoot + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
            throw 'Archive selections must be inside GameDirectory.'
        }
        if ([IO.Path]::GetExtension($fullPath) -ne '.psarc') { throw 'Archive selections must be PSARC files.' }
        Get-Item -LiteralPath $fullPath
    }
}
else {
    $archiveFiles = @((Get-Item -LiteralPath (Join-Path $gameRoot 'songs.psarc')))
    $dlcDirectory = Join-Path $gameRoot 'dlc'
    if (Test-Path -LiteralPath $dlcDirectory) {
        $archiveFiles += @(Get-ChildItem -LiteralPath $dlcDirectory -Recurse -File -Filter '*_p.psarc')
    }
}
$archiveFiles = @($archiveFiles | Sort-Object FullName -Unique)
$records = [Collections.Generic.List[object]]::new()
$sources = [Collections.Generic.List[object]]::new()
$errors = [Collections.Generic.List[object]]::new()
$number = 0
foreach ($archiveFile in $archiveFiles) {
    ++$number
    $relativeArchive = [IO.Path]::GetRelativePath($gameRoot, $archiveFile.FullName).Replace('\', '/')
    if ($number -eq 1 -or $number % 25 -eq 0 -or $number -eq $archiveFiles.Count) {
        Write-Host "[$number/$($archiveFiles.Count)] $relativeArchive"
    }
    $package = $null
    $source = [ordered]@{
        archive = $relativeArchive
        bytes = $archiveFile.Length
        last_write_utc = $archiveFile.LastWriteTimeUtc.ToString('o')
        sha256 = $null
        package_author = $null
        status = 'ok'
        arrangement_records = 0
    }
    try {
        if ($HashArchives) { $source.sha256 = (Get-FileHash -LiteralPath $archiveFile.FullName).Hash.ToLowerInvariant() }
        $package = $constructor.Invoke([object[]]@([string]$archiveFile.FullName))
        try { $source.package_author = $package.ExtractToolkitInfo().PackageAuthor }
        catch { $source.package_author = $null } # Not required for gameplay identity.
        foreach ($entry in $package.TOC.Entries) {
            if ($entry.Path -notmatch '^manifests/.*\.json$') { continue }
            if ($entry.Length -gt 16MB) { throw "Manifest exceeds 16 MiB: $($entry.Path)" }
            $stream = [IO.MemoryStream]::new()
            try {
                $package.InflateEntry($entry, $stream)
                $document = [Text.Encoding]::UTF8.GetString($stream.ToArray()) | ConvertFrom-Json -AsHashtable -Depth 100
            }
            finally { $stream.Dispose() }
            $entries = Get-Field $document 'Entries'
            if ($entries -isnot [Collections.IDictionary]) { continue }
            foreach ($entryId in $entries.Keys) {
                $attributes = Get-Field $entries[$entryId] 'Attributes'
                if ($attributes -isnot [Collections.IDictionary]) { continue }
                $songKey = Get-Field $attributes 'SongKey'
                if ($null -eq $songKey) { continue }
                $id = Get-Field $attributes 'PersistentID'
                if ($null -eq $id) { $id = $entryId }
                if ($id -notmatch '^[0-9A-Fa-f]{32}$' -or $entryId -ine $id) {
                    throw "Invalid or inconsistent arrangement ID in $($entry.Path)"
                }
                $properties = Get-Field $attributes 'ArrangementProperties'
                $records.Add([ordered]@{
                    archive = $relativeArchive
                    manifest = $entry.Path
                    persistent_id = $id.ToUpperInvariant()
                    song_key = $songKey
                    song_event = Get-Field $attributes 'SongEvent'
                    title = Get-Field $attributes 'SongName'
                    artist = Get-Field $attributes 'ArtistName'
                    arrangement_name = Get-Field $attributes 'ArrangementName'
                    arrangement_type = Get-Field $attributes 'ArrangementType'
                    route_mask = Get-Field $properties 'routeMask'
                    path_lead = Get-Field $properties 'pathLead'
                    path_rhythm = Get-Field $properties 'pathRhythm'
                    path_bass = Get-Field $properties 'pathBass'
                    represent = Get-Field $properties 'represent'
                    bonus = Get-Field $properties 'bonusArr'
                    shipping = Get-Field $attributes 'Shipping'
                    song_partition = Get-Field $attributes 'SongPartition'
                    arrangement_sort = Get-Field $attributes 'ArrangementSort'
                    song_length_s = Get-Field $attributes 'SongLength'
                })
                ++$source.arrangement_records
            }
        }
    }
    catch {
        $source.status = 'error'
        $errors.Add([ordered]@{archive = $relativeArchive; error = $_.Exception.Message})
        Write-Warning "$relativeArchive : $($_.Exception.Message)"
    }
    finally { if ($null -ne $package) { $package.Dispose() } }
    $sources.Add($source)
}

$catalog = [ordered]@{
    schema_version = 1
    complete = ($errors.Count -eq 0)
    generated_at_utc = [DateTime]::UtcNow.ToString('o')
    source = [ordered]@{
        game_directory = $gameRoot
        parser_sha256 = (Get-FileHash -LiteralPath $parserFile).Hash.ToLowerInvariant()
        selection = $(if ($Archive) { 'selected_archives' } else { 'installed_pc_archives' })
        archives = $sources.ToArray()
        errors = $errors.ToArray()
    }
    arrangements = @($records | Sort-Object archive, persistent_id)
}
$parent = [IO.Path]::GetDirectoryName($outputFile)
[void][IO.Directory]::CreateDirectory($parent)
$temporary = Join-Path $parent ([IO.Path]::GetFileName($outputFile) + '.' + [Guid]::NewGuid().ToString('N') + '.tmp')
try {
    [IO.File]::WriteAllText($temporary, ($catalog | ConvertTo-Json -Depth 10), [Text.UTF8Encoding]::new($false))
    [IO.File]::Move($temporary, $outputFile, [bool]$Overwrite)
}
finally { if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary } }
Write-Host "Exported $($records.Count) entries from $($archiveFiles.Count) archives to $outputFile"
if ($errors.Count) { Write-Warning 'Catalog is incomplete. The resolver will refuse to resolve IDs.'; exit 2 }
