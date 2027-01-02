# ? = the menu of the house server (only when somebody types, not in programs)
case $- in *i*) [ -n "$BASH_VERSION" ] && alias ?='scan-control' ;; esac
