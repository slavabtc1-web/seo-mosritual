$paths = @(
  "C:\Users\Administrator\.cursor\projects\c-SEO\assets\c__Users_Administrator_AppData_Roaming_Cursor_User_workspaceStorage_838f0a2c699990de78e952fe86339262_images_image-05a173cf-b87b-4ed5-a454-f5af9398aa81.png",
  "C:\Users\Administrator\.cursor\projects\c-SEO\assets\c__Users_Administrator_AppData_Roaming_Cursor_User_workspaceStorage_838f0a2c699990de78e952fe86339262_images_image-3c6b1217-faa6-446e-86a7-eb9256c62cc6.png",
  "C:\Users\Administrator\.cursor\projects\c-SEO\assets\c__Users_Administrator_AppData_Roaming_Cursor_User_workspaceStorage_838f0a2c699990de78e952fe86339262_images_image-23c2cede-ea70-4c20-a4d8-f25ca82194ed.png"
)

Add-Type -AssemblyName System.Drawing

foreach ($p in $paths) {
  $bmp = [System.Drawing.Bitmap]::FromFile($p)
  $counts = @{}
  for ($x = 0; $x -lt $bmp.Width; $x++) {
    for ($y = 0; $y -lt $bmp.Height; $y++) {
      $c = $bmp.GetPixel($x, $y)
      if ($c.A -gt 10) {
        $k = "{0},{1},{2}" -f $c.R, $c.G, $c.B
        if ($counts.ContainsKey($k)) { $counts[$k]++ } else { $counts[$k] = 1 }
      }
    }
  }

  $top = $counts.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 5
  Write-Output ("FILE=" + $p)
  foreach ($t in $top) {
    $rgb = $t.Key.Split(",")
    $hex = "#{0:X2}{1:X2}{2:X2}" -f [int]$rgb[0], [int]$rgb[1], [int]$rgb[2]
    Write-Output ("TOP=" + $t.Key + " HEX=" + $hex + " COUNT=" + $t.Value)
  }
  $cx = [int]($bmp.Width / 2)
  $cy = [int]($bmp.Height / 2)
  $cc = $bmp.GetPixel($cx, $cy)
  $chex = "#{0:X2}{1:X2}{2:X2}" -f $cc.R, $cc.G, $cc.B
  Write-Output ("CENTER_HEX=" + $chex)
  $bmp.Dispose()
  Write-Output "---"
}
