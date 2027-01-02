# only when somebody types, not in programs: ? = the menu of the house server, and after the login where it runs
case $- in *i*) if [ -n "$BASH_VERSION" ]; then
  alias ?='scan-control'
  shopt -q login_shell && [ "$(id -u)" != 0 ] && [ -z "$SC_SHOWN" ] && { export SC_SHOWN=1; scan-control logo; }
fi ;; esac
