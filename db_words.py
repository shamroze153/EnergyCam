"""What the page says when the database does not answer: the reason in plain
words, and never a password or an address in it. Pure; taken out of
rooms_dashboard.py on 23 Dec, unchanged."""



def why_unreachable(e):
    """Name the cause from the driver's text, without repeating the text.

    Withholding the message entirely was the cautious choice and the wrong
    one. It carries the host, the user and the database name, so it cannot
    be printed -- but what it *says* is the only thing that separates a
    wrong password from a role that was never created from a host that does
    not resolve, and those have completely different answers. Three deploys
    were spent guessing between them.

    So the text is read and thrown away, and only the verdict is shown.
    """
    text = str(e).lower()
    if "password authentication failed" in text:
        return ("The password was refused. Either it is not the one this"
                " role has, or the role does not exist -- PostgreSQL"
                " answers both the same way, on purpose. Check with:"
                "\n\n    SELECT rolname FROM pg_roles"
                " WHERE rolname LIKE 'energycam%';")
    if "does not exist" in text:
        return ("The role or the database named in the connection string"
                " does not exist. If the roles were never created, that is"
                " sql/02_roles.sql, then sql/04_rooms.sql for the grants.")
    if "tenant or user not found" in text:
        return ("The pooler does not know this user. Through the pooler the"
                " user name is role.projectref -- the role, a dot, then the"
                " project's reference -- not the bare role name.")
    if "circuit breaker" in text:
        return ("The pooler has stopped accepting this login for a few"
                " minutes after too many failed attempts. Wait five minutes;"
                " if it comes back, the password is wrong.")
    if "could not translate host name" in text or "nodename nor" in text:
        return ("The host name does not resolve: either this machine is not"
                " on the internet right now, or the address is mistyped."
                " Check the internet first -- the camera cable carries no"
                " internet, only the Wi-Fi does.")
    if ("network is unreachable" in text or "no route to host" in text
            or "unreachable network" in text or "10051" in text
            or "10065" in text):
        return ("This machine cannot reach the internet right now. The camera"
                " cable carries no internet; check that the Wi-Fi is on and"
                " connected. The page tries again by itself every thirty"
                " seconds.")
    if ("max client" in text or "emaxconn" in text or "too many clients" in text
            or "remaining connection slots" in text):
        return ("The database has too many connections open at once. Close"
                " any extra copies of this page -- each open tab asks for its"
                " own -- and it clears within a minute.")
    if ("server closed the connection" in text or "connection reset" in text
            or "connection abort" in text or "could not receive data" in text
            or "eof detected" in text or "10053" in text or "10054" in text):
        return ("The connection dropped part way: the internet blinked, or the"
                " database restarted. It usually comes back by itself; this"
                " page tries again every thirty seconds.")
    if "timeout" in text or "timed out" in text:
        return ("Nothing answered in time. From a host, this is usually"
                " Supabase's direct address, which answers only on IPv6 --"
                " use the Session pooler string instead.")
    if "connection refused" in text:
        return ("The host answered and refused the port. Check the port in"
                " the string: the pooler is not always 5432.")
    if "pg_hba" in text or "ssl" in text:
        return ("The server refused the connection's settings. DB_SSLMODE"
                " should be \"require\".")
    return ("The driver gave no cause this page recognises. Running the"
            " same connection string from the office machine will show the"
            " message in full, where it is safe to read.")


def masked_text(e, url):
    """The driver's own words, with everything that identifies the database
    taken out.

    The verdict above is a guess from the text; this is the text. With the
    host, the user, the password and any address replaced by stars, what
    is left -- "Network is unreachable", "max clients reached" -- says what
    went wrong and nothing about where the database lives, so it can be
    shown, photographed and pasted into a chat.
    """
    import re
    from urllib.parse import unquote, urlparse

    text = " ".join(str(e).split())
    secrets = []
    try:
        parts = urlparse(url or "")
        for part in (parts.hostname, parts.username, parts.password,
                     (parts.path or "").lstrip("/")):
            if part:
                secrets += [part, unquote(part)]
        if parts.username:
            secrets += unquote(parts.username).split(".")
    except ValueError:
        pass
    keep = {"postgres"}          # the default database: it names nothing
    for secret in sorted({x for x in secrets if x and len(x) >= 3
                          and x not in keep}, key=len, reverse=True):
        text = text.replace(secret, "***")
    text = re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "*.*.*.*", text)
    text = re.sub(r"\b(?:[0-9a-fA-F]{1,4}:){3,7}[0-9a-fA-F]{0,4}\b", "*:*",
                  text)
    text = re.sub(r"[\w.-]+\.supabase\.(?:co|com)", "***", text)
    return text[:400]


def connection_hint(url):
    """Why this probably failed, without printing the credential.

    The message on its own is correct and useless: it withholds the
    driver's text because that text carries the host, the user and the
    database name, and this page gets photographed. But "unreachable" sends
    somebody hunting through firewall rules when the actual cause is
    usually one of two things, and both are visible from here without
    revealing anything.

    The first is a connection string that was never filled in -- the
    example from the documentation pasted whole, dots and all. The second
    only happens when hosted: Supabase's direct host answers on IPv6, and a
    host that is IPv4-only cannot reach it however correct the password is.
    The pooler address is the same database over IPv4.
    """
    if not url:
        return ("\n\nNo connection string is set at all. On this machine that"
                " is DASHBOARD_DATABASE_URL in .env; when hosted it goes in"
                " the host's secrets, never in the repository.")
    if "..." in url:
        return ("\n\nThe connection string still has `...` in it, so it is"
                " the example from the documentation rather than the real"
                " one. Copy the DASHBOARD_DATABASE_URL line out of .env on"
                " the office machine and paste that value instead.")
    if ".supabase.co" in url and "pooler" not in url:
        return ("\n\nIf this page is hosted rather than on the office"
                " machine: Supabase's direct host answers on IPv6 and most"
                " hosts only speak IPv4, which fails exactly like a wrong"
                " password. Use the Session pooler string from Supabase ->"
                " Project Settings -> Database instead, keeping the"
                " energycam_dashboard role.")
    return ""
