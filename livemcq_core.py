APP_URL = "https://app.livemcq.com/app"

AUTH_HOSTS = (
    "accounts.google.com",
    "google.com",
    "googleapis.com",
    "gstatic.com",
    "googleusercontent.com",
    "firebaseapp.com",
    "firebase.com",
    "facebook.com",
    "fbcdn.net",
    "cloudflare.com",
    "challenges.cloudflare.com",
    "apple.com",
)


def is_allowed(uri):
    if uri in ("about:blank",) or uri.startswith(("blob:", "data:")):
        return True
    try:
        scheme, rest = uri.split("://", 1)
    except ValueError:
        return False
    if scheme.lower() != "https":
        return False
    host = rest.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0].lower()
    host = host.split("@")[-1].split(":")[0]
    if not host:
        return False
    if host == "livemcq.com" or host.endswith(".livemcq.com"):
        return True
    for allowed in AUTH_HOSTS:
        if host == allowed or host.endswith("." + allowed):
            return True
    return False
