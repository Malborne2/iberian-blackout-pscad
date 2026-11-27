r"""Make sure a freshly launched PSCAD holds a licence certificate (S30 sec 26).

The Educational certificate lapses about every 24 h. A PSCAD launched after that is logged in but holds no certificate,
and every settings/project call fails with "PermissionError: This command requires a valid license to run" (tst_pv,
2026-11-27). The owner's manual fix is the GUI menu Licensing > Certificate > Acquire; this does the same through the
automation API (mhi.pscad: licensed / get_available_certificates / get_certificate). It never logs in and never types
credentials: if the user is not logged in, it reports that and the run fails for the owner to log in.
"""
import time


def ensure_licence(pscad, log=print, tries=4, wait=15.0):
    """Acquire a certificate if none is held. Returns True when licensed."""
    for k in range(tries):
        try:
            if pscad.licensed():
                if k: log(f"licence: certificate acquired (attempt {k})")
                return True
            if not pscad.logged_in():
                log("licence: PSCAD is NOT logged in - the owner must log in (no automatic login)"); return False
            certs = pscad.get_available_certificates(refresh=True)
            cl = list(certs.values()) if isinstance(certs, dict) else list(certs)
            if not cl: log(f"licence: no certificate available (attempt {k + 1})")
            else:
                log(f"licence: no certificate held; acquiring {cl[0]} (attempt {k + 1})"); pscad.get_certificate(cl[0])
        except Exception as e:
            log(f"licence: attempt {k + 1} raised {e!r}")
        time.sleep(wait)
    try: ok = pscad.licensed()
    except Exception: ok = False
    log(f"licence: {'acquired' if ok else 'FAILED to acquire a certificate'} after {tries} attempts"); return ok
