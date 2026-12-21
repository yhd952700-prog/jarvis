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
$form.Controls.Add($box)
[System.Windows.Forms.Application]::Run($form)
