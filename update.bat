<# :
@echo off
set "SELF=%~f0"
start "" powershell -NoProfile -ExecutionPolicy Bypass -STA -WindowStyle Hidden -Command "iex ([IO.File]::ReadAllText($env:SELF))"
exit /b
#>

Add-Type -AssemblyName PresentationFramework

# Beheerdersrechten vragen
$me = [Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
if (-not $me.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    try { Start-Process -FilePath $env:SELF -Verb RunAs } catch {
        [void][System.Windows.MessageBox]::Show('Beheerdersrechten zijn nodig om te updaten.', 'MS New Jersey')
    }
    exit
}

$appDir  = 'C:\Program Files (x86)\MS New Jersey'
$baseUrl = 'https://raw.githubusercontent.com/scheepsapp/Update_Ms_New_Jersey/refs/heads/main'
$files   = 'reizen.html', 'adn.html', 'index.html', 'waterstanden.html', 'mannheim.html'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$oud = '1.0'
if (Test-Path "$appDir\versie.txt") { $oud = (Get-Content "$appDir\versie.txt" -TotalCount 1).Trim() }
$nieuw = '1.1'
try { $nieuw = (New-Object Net.WebClient).DownloadString("$baseUrl/versie.txt").Trim() } catch {}

[xml]$xaml = @'
<Window xmlns="http://schemas.microsoft.com/winfx/2006/xaml/presentation"
        xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"
        Title="MS New Jersey - Update" Width="520" SizeToContent="Height" ResizeMode="CanMinimize"
        WindowStartupLocation="CenterScreen" Background="Black" FontFamily="Segoe UI" FontSize="13">
  <Window.Resources>
    <Style TargetType="TextBlock"><Setter Property="Foreground" Value="#E8EEF2"/></Style>
    <Style TargetType="Button">
      <Setter Property="Foreground" Value="White"/><Setter Property="Background" Value="#148F81"/>
      <Setter Property="BorderBrush" Value="#148F81"/><Setter Property="FontWeight" Value="SemiBold"/>
      <Setter Property="Height" Value="36"/><Setter Property="Margin" Value="0,8,0,0"/>
      <Setter Property="Template"><Setter.Value>
        <ControlTemplate TargetType="Button">
          <Border x:Name="b" CornerRadius="8" BorderThickness="1" Background="{TemplateBinding Background}" BorderBrush="{TemplateBinding BorderBrush}">
            <ContentPresenter HorizontalAlignment="Center" VerticalAlignment="Center"/>
          </Border>
          <ControlTemplate.Triggers>
            <Trigger Property="IsMouseOver" Value="True"><Setter TargetName="b" Property="Opacity" Value="0.85"/></Trigger>
            <Trigger Property="IsKeyboardFocused" Value="True"><Setter TargetName="b" Property="BorderBrush" Value="White"/></Trigger>
          </ControlTemplate.Triggers>
        </ControlTemplate>
      </Setter.Value></Setter>
    </Style>
  </Window.Resources>
  <Grid Margin="10">
    <!-- 1: update beschikbaar -->
    <Border x:Name="P1" CornerRadius="12" BorderBrush="#26333D" BorderThickness="1" Background="#0B1D2A">
      <StackPanel>
        <Border Background="#102A40" CornerRadius="12,12,0,0" Padding="12">
          <StackPanel>
            <DockPanel><Border DockPanel.Dock="Right" Background="#0D3B30" CornerRadius="8" Padding="6,2" VerticalAlignment="Top"><TextBlock Text="UPDATE" Foreground="#19C65B" FontSize="10" FontWeight="Bold"/></Border>
              <TextBlock Text="&#x2693;" Foreground="#35C7BE" FontSize="22" FontFamily="Segoe UI Symbol"/></DockPanel>
            <TextBlock Text="MS NEW JERSEY" FontSize="20" FontWeight="Bold" Margin="0,4,0,0"/>
            <TextBlock Text="SCHEEPSAPP SOFTWARE UPDATE" FontSize="10"/>
            <Separator Margin="0,12" Background="#3A5266"/>
            <TextBlock x:Name="Kop" Text="Er is een update beschikbaar!" FontSize="16" FontWeight="SemiBold"/>
            <TextBlock x:Name="Uitleg" Text="Er staat een nieuwe versie klaar voor uw scheepsapp." Margin="0,6"/>
            <DockPanel><TextBlock x:Name="Oud" DockPanel.Dock="Right" FontWeight="Bold"/><TextBlock Text="Huidige versie"/></DockPanel>
            <DockPanel Margin="0,8,0,0"><TextBlock x:Name="Nieuw" DockPanel.Dock="Right" FontWeight="Bold" Foreground="#35C7BE"/><TextBlock Text="Nieuwe versie"/></DockPanel>
          </StackPanel>
        </Border>
        <StackPanel Margin="8,0,8,8">
          <Button x:Name="Start" Content="Updaten"/>
          <Button x:Name="Annuleer" Content="Annuleren" Background="Transparent" BorderBrush="#5D7484" IsCancel="True"/>
        </StackPanel>
      </StackPanel>
    </Border>
    <!-- 2: uitvoeren -->
    <Border x:Name="P2" Visibility="Collapsed" CornerRadius="12" BorderBrush="#2A2A2A" BorderThickness="1" Padding="12">
      <StackPanel>
        <TextBlock Text="Update uitvoeren" FontSize="16" FontWeight="SemiBold"/>
        <TextBlock x:Name="Status" Text="Bestanden downloaden en installeren..." Margin="0,10"/>
        <TextBlock x:Name="Procent" Text="0%" FontSize="18" FontWeight="Bold" Foreground="#19C65B"/>
        <ProgressBar x:Name="Balk" Height="9" Margin="0,8" Maximum="100" Foreground="#148F81" Background="#222" BorderThickness="0"/>
        <DockPanel><TextBlock x:Name="Aantal" DockPanel.Dock="Right" FontSize="10"/><TextBlock Text="Totale voortgang" FontSize="10"/></DockPanel>
        <Separator Margin="0,16" Background="#222"/>
        <DockPanel><TextBlock x:Name="Tijd" DockPanel.Dock="Right" Text="00:00"/><TextBlock Text="Verstreken tijd"/></DockPanel>
        <DockPanel Margin="0,8,0,0"><TextBlock x:Name="Rest" DockPanel.Dock="Right" Text="Berekenen..."/><TextBlock Text="Resterende tijd"/></DockPanel>
      </StackPanel>
    </Border>
    <!-- 3: voltooid of mislukt -->
    <Border x:Name="P3" Visibility="Collapsed" CornerRadius="12" BorderBrush="#2A2A2A" BorderThickness="1" Padding="12">
      <StackPanel>
        <TextBlock x:Name="Icoon" Text="&#x2714;" FontSize="28" Foreground="#19C65B" HorizontalAlignment="Center"/>
        <TextBlock x:Name="Titel" Text="Update succesvol!" FontSize="16" FontWeight="SemiBold" HorizontalAlignment="Center" Margin="0,8"/>
        <TextBlock x:Name="Tekst" Text="Alle bestanden zijn bijgewerkt." TextWrapping="Wrap" TextAlignment="Center"/>
        <TextBlock x:Name="Label" Text="100% VOLTOOID" FontSize="10" FontWeight="Bold" Foreground="#19C65B" HorizontalAlignment="Center" Margin="0,10"/>
        <Border x:Name="Info" Background="#222" CornerRadius="8" Padding="9"><TextBlock Text="Nieuwe versie ge&#239;nstalleerd" FontWeight="SemiBold" HorizontalAlignment="Center"/></Border>
        <Button x:Name="Sluit" Content="Sluiten"/>
      </StackPanel>
    </Border>
  </Grid>
</Window>
'@

$win = [Windows.Markup.XamlReader]::Load((New-Object Xml.XmlNodeReader $xaml))
$ui = @{}
'P1','P2','P3','Kop','Uitleg','Oud','Nieuw','Start','Annuleer','Status','Procent','Balk','Aantal','Tijd','Rest','Icoon','Titel','Tekst','Label','Info','Sluit' |
    ForEach-Object { $ui[$_] = $win.FindName($_) }
$ui.Oud.Text = $oud
$ui.Nieuw.Text = $nieuw
if ($oud -eq $nieuw) {
    $ui.Kop.Text = 'U hebt de nieuwste versie'
    $ui.Uitleg.Text = 'U kunt de bestanden opnieuw installeren.'
    $ui.Start.Content = 'Opnieuw installeren'
}
$script:bezig = $false

# Houdt het venster levend tijdens het werk
function Ververs {
    $t = $klok.Elapsed
    $ui.Tijd.Text = '{0:00}:{1:00}' -f [math]::Floor($t.TotalMinutes), $t.Seconds
    $win.Dispatcher.Invoke([Action]{}, [Windows.Threading.DispatcherPriority]::Background)
    Start-Sleep -Milliseconds 40
}
function Voortgang($p, $n) {
    $ui.Balk.Value = $p
    $ui.Procent.Text = "$p%"
    $ui.Aantal.Text = "$n van $($files.Count) bestanden"
}

$ui.Start.Add_Click({
    $script:bezig = $true
    $ui.P1.Visibility = 'Collapsed'; $ui.P2.Visibility = 'Visible'
    $klok = [Diagnostics.Stopwatch]::StartNew()
    $temp = Join-Path $env:TEMP ('njupdate_' + [guid]::NewGuid())
    try {
        New-Item -ItemType Directory -Path $temp, $appDir -Force -ErrorAction Stop | Out-Null
        # Eerst alles downloaden, pas daarna installeren
        $i = 0
        Voortgang 0 0
        foreach ($f in $files) {
            $ui.Status.Text = "Downloaden: $f"
            $wc = New-Object Net.WebClient
            $taak = $wc.DownloadFileTaskAsync("$baseUrl/$f", "$temp\$f")
            $min = $klok.ElapsedMilliseconds + 400
            while (-not $taak.IsCompleted -or $klok.ElapsedMilliseconds -lt $min) { Ververs }
            if ($taak.IsFaulted -or (Get-Item "$temp\$f").Length -eq 0) { throw "Downloaden van $f is mislukt. Controleer de internetverbinding." }
            $i++
            Voortgang ($i * 18) $i
            $ui.Rest.Text = '{0} sec.' -f [math]::Ceiling($klok.Elapsed.TotalSeconds / $i * ($files.Count - $i))
        }
        $ui.Status.Text = 'Bestanden installeren...'
        foreach ($f in $files) {
            $doel = "$appDir\$f"
            if (Test-Path $doel) { attrib -h -s -r $doel }
            Copy-Item "$temp\$f" $doel -Force -ErrorAction Stop
            attrib +h +s +r $doel
            Ververs
        }
        Set-Content "$appDir\versie.txt" $nieuw -ErrorAction Stop
        Voortgang 100 $files.Count
        $ui.Rest.Text = '0 sec.'
    } catch {
        $ui.Icoon.Text = [string][char]0x2716
        $ui.Icoon.Foreground = '#E5534B'
        $ui.Titel.Text = 'Update mislukt'
        $ui.Tekst.Text = "$($_.Exception.Message)`nStart het programma opnieuw om het nog eens te proberen."
        $ui.Label.Visibility = 'Collapsed'
        $ui.Info.Visibility = 'Collapsed'
    }
    Remove-Item $temp -Recurse -Force -ErrorAction SilentlyContinue
    $script:bezig = $false
    $ui.P2.Visibility = 'Collapsed'; $ui.P3.Visibility = 'Visible'
})
$ui.Annuleer.Add_Click({ $win.Close() })
$ui.Sluit.Add_Click({ $win.Close() })
$win.Add_Closing({ if ($script:bezig) { $_.Cancel = $true } })
$win.Add_ContentRendered({ [void]$win.Activate() })
[void]$win.ShowDialog()