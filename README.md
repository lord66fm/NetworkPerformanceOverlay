# Network Performance Overlay

A compact Windows desktop overlay that probes each active IPv4 adapter independently.

## What it measures

For every active adapter with an IPv4 address and default gateway:

- **GW**: ICMP ping to that adapter's default gateway.
- **NET**: ICMP ping to `1.1.1.1`.
- Each ping is source-bound with Windows `ping.exe -S <adapter IPv4>`, so Ethernet and Wi-Fi are not accidentally measured through the same selected route.
- `TIMEOUT` means the probe did not receive a reply. Some networks block ICMP, so timeout is not always proof that the network is down.

## Requirements

- Windows 10/11
- Python 3.10+
- Internet access for the NET probe
- ICMP allowed by the local network/firewall for meaningful ping results

## Run from source

1. Extract the project.
2. Double-click `run_windows.bat`.
3. The overlay appears near the top-left. Drag it with the left mouse button.
4. Right-click the overlay and choose **Exit** to close it.

## Build standalone EXE

On a Windows PC with Python installed:

1. Double-click `build_windows.bat`.
2. Wait for PyInstaller to finish.
3. The executable is created at `dist\NetworkPerformanceOverlay.exe`.

The EXE is a one-file, windowed build. The first launch can take a moment while PyInstaller extracts its bundled runtime.

## Display

Example (illustrative):

`ETH  GW 1 ms / NET 8 ms   |   WIFI  GW 4 ms / NET 17 ms`

Latency values are color-coded: green (up to 50 ms), yellow (51–100 ms), red (over 100 ms), and red for timeout. These are visual thresholds, not universal definitions of a good connection.

## Current v1 limitations

- IPv4 only.
- Detects adapters that have an IPv4 default gateway. A connected adapter without a default gateway is not shown.
- Public target is currently `1.1.1.1`.
- ICMP measurements are periodic samples, not a continuous traffic-quality guarantee.
- Windows PowerShell's `Get-NetIPConfiguration` is used for adapter discovery.
- No installer, tray icon, auto-start, settings panel, or hotkey yet.

## Troubleshooting

- If no adapters appear, run `Get-NetIPConfiguration` in PowerShell and check that the adapter is Up and has an IPv4 address and default gateway.
- If a line shows `TIMEOUT`, test whether the gateway/public target responds to ICMP from that network.
- If the adapter label appears as `NET`, Windows did not identify it as Ethernet or Wi-Fi from its adapter name/description.

## Build through GitHub Actions (without local Windows build tools)

The included `.github/workflows/build-windows.yml` can build the EXE on a Windows GitHub runner. Push the project to a GitHub repository, open **Actions → Build Windows EXE → Run workflow**, then download the `NetworkPerformanceOverlay-Windows` artifact from the completed run. A tagged push such as `v1.0.0` also triggers the workflow.


## Build through GitHub Actions (no local Python build needed)

1. Create a new GitHub repository.
2. Extract this ZIP and upload/commit the contents of the `NetworkPerformanceOverlay` folder to the repository root. Make sure the hidden `.github` folder is included.
3. Push to the `main` branch. GitHub Actions will automatically build the Windows EXE.
4. Open the repository's **Actions** tab, select the latest **Build Windows EXE** run, and download the artifact named `NetworkPerformanceOverlay-Windows-x64`.
5. Extract the artifact ZIP and run `NetworkPerformanceOverlay.exe`.

You can also start a build manually from **Actions → Build Windows EXE → Run workflow**.
