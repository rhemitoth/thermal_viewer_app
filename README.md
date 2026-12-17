# Thermal Image Viewer

Windows app that turns raw (black-looking) thermal TIFFs into colour-mapped images
(plasma colour scale, one scale per image, with a colour bar). Python port of `visualize_tiffs.R`.

## For your colleague (no programming needed)
1. Download and double-click `ThermalImageViewer-Setup.exe`.
   (Windows may show a blue "Windows protected your PC" box because the installer isn't
   code-signed: click **More info -> Run anyway**.)
2. Open **Thermal Image Viewer** from the Start menu / desktop.
3. Choose the folder with the TIFFs, choose a folder to save the pictures in, click **Run**.

## For you: getting the Windows installer
You can't build a Windows .exe on a Mac, so GitHub builds it for you for free:
1. Create a (private) GitHub repo and push this folder to it.
2. On GitHub: **Actions -> Build Windows installer -> Run workflow**.
3. When it finishes (~5 min), open the run and download the **ThermalImageViewer-Setup** artifact (a zip containing the installer). Send the .exe to your colleague.

## Running from source (optional)
    pip install numpy pillow matplotlib
    python thermal_viewer.py
