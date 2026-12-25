r"""Close the Windows firewall notices that every newly built PSCAD solver opens (owner request 2026-12-25; S36 sec 69).
Windows opens one PickerHost.exe ("FirewallNotificationDialogServer") per new program that listens on a port, i.e. each freshly built v2.exe / gfmb.exe,
and never closes it: 382 of them held 16.6 GB of memory and grew pagefile.sys to 55 GB (C: down to 7 GB). Closing one is the same as pressing
Cancel: no firewall rule or setting is changed. The solver talks to PSCAD on the same machine, so the runs are not affected.
usage: python iberia_eq\pscad\close_fw_notices.py [--age 30]   (closes notices older than --age s; the part2 driver calls close_notices() every minute)
"""
import subprocess, sys

def close_notices(age=30):
    ps = ("$n = 0; Get-CimInstance Win32_Process -Filter \"Name='PickerHost.exe'\" | ?{ $_.CommandLine -match 'FirewallNotificationDialogServer' -and "
          f"((Get-Date) - $_.CreationDate).TotalSeconds -gt {int(age)} }} | % {{ Stop-Process -Id $_.ProcessId -Force -EA 0; $n++ }}; $n")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True)
    try: return int(r.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError): return 0

if __name__ == "__main__":
    age = int(sys.argv[sys.argv.index("--age") + 1]) if "--age" in sys.argv else 30
    print(f"closed {close_notices(age)} firewall notice(s)")
