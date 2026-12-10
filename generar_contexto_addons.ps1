$OutputFile = "contexto_odoo.txt"
$ExcludeDirs = @(".git", "__pycache__", "venv", ".venv", ".idea", ".vscode")
$IncludeExts = @(".py", ".xml", ".csv", ".js", ".json", ".md", ".yml", ".yaml")

$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$rootPath = (Get-Location).Path
$writer = New-Object System.IO.StreamWriter((Join-Path $rootPath $OutputFile), $false, $utf8NoBom)

$writer.WriteLine("=== CONTEXTO DEL PROYECTO ODOO ADDONS ===")
$writer.WriteLine("Fecha: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')")
$writer.WriteLine("")
$writer.WriteLine("=== 1. ESTRUCTURA DEL PROYECTO ===")

$files = Get-ChildItem -Recurse -File | Where-Object {
    $relPath = $_.FullName.Substring($rootPath.Length)
    $parts = $relPath.Split([System.IO.Path]::DirectorySeparatorChar)
    $inExcludedDir = $false
    foreach ($p in $parts) {
        if ($ExcludeDirs -contains $p) { $inExcludedDir = $true; break }
    }
    -not $inExcludedDir -and $_.Name -ne ".env" -and $_.Name -notlike "contexto*.txt"
}

foreach ($f in $files) {
    $rel = "." + $f.FullName.Substring($rootPath.Length).Replace("\", "/")
    $writer.WriteLine($rel)
}

$writer.WriteLine("")
$writer.WriteLine("=== 2. CODIGO FUENTE ===")

foreach ($f in $files) {
    if ($IncludeExts -contains $f.Extension.ToLower()) {
        $rel = "." + $f.FullName.Substring($rootPath.Length).Replace("\", "/")
        $writer.WriteLine("========================================")
        $writer.WriteLine("ARCHIVO: $rel")
        $writer.WriteLine("========================================")
        $content = Get-Content -Path $f.FullName -Raw -Encoding UTF8
        $writer.WriteLine($content)
        $writer.WriteLine("")
    }
}

$writer.Close()
Write-Host "Archivo generado: $OutputFile" -ForegroundColor Green