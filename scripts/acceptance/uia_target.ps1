# UIA checklist target window: a real WinForms form with a TextBox.
# Hosted-runner Notepad exposes only a Pane descendant (no editor in
# the UIA tree), so the checklist drives this window instead; it is a
# genuine top-level window with a genuine editable control.
Add-Type -AssemblyName System.Windows.Forms
$form = New-Object System.Windows.Forms.Form
$form.Text = "Jarvis UIA Target"
$form.Width = 640
$form.Height = 360
$box = New-Object System.Windows.Forms.TextBox
$box.Name = "JarvisUiaEdit"
$box.AccessibleName = "JarvisUiaEdit"
$box.AccessibleRole = [System.Windows.Forms.AccessibleRole]::Text
$box.Multiline = $true
$box.Dock = [System.Windows.Forms.DockStyle]::Fill
$box.Text = "Jarvis UIA " + [string]::Concat(
    [char]0x4E2D, [char]0x6587, [char]0x8F93,
    [char]0x5165, [char]0x63A2, [char]0x9488) + " 123"
$form.Controls.Add($box)
[System.Windows.Forms.Application]::Run($form)
