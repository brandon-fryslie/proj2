# proj2.plugin.zsh - ZSH plugin for proj2
#
# Configuration (set BEFORE sourcing):
#   PROJ2_CMD        Path to proj2 command (default: proj2)
#   PROJ2_BIND       Keybinding (default: ^[P / Alt-Shift-P, empty to disable)
#   P2_HOOKS_FILE    Per-project hooks file (default: .p2rc)
#
# Hooks:
#   p2_pre_hook()    Called before executing, receives cmd as $1
#   p2_post_hook()   Called after execution, receives cmd as $1
#
# Variables:
#   P2_CURRENT       Set to current project name after selection
#

: ${PROJ2_CMD:=proj2}
: ${PROJ2_BIND:=^[P}
: ${P2_HOOKS_FILE:=.p2rc}

_p2_run_project_hooks() {
    if [[ -d "$PWD" ]]; then
        export P2_CURRENT="${PWD:t}"
        [[ -f "$PWD/$P2_HOOKS_FILE" ]] && source "$PWD/$P2_HOOKS_FILE"
    fi
}

_p2_execute() {
    local cmd="$1"
    [[ -z "$cmd" ]] && return 0
    print -s -- "$cmd"
    (( ${+functions[p2_pre_hook]} )) && p2_pre_hook "$cmd"
    eval "$cmd"
    local ret=$?
    _p2_run_project_hooks
    (( ${+functions[p2_post_hook]} )) && p2_post_hook "$cmd"
    return $ret
}

proj2() {
    emulate -L zsh
    setopt local_options
    local edit_mode=0
    local pass_through=()

    while [[ $# -gt 0 ]]; do
        case "$1" in
            -e|--edit) edit_mode=1; shift ;;
            --) shift; pass_through+=("$@"); break ;;
            --list|--version|--path|--preview|init)
                command "$PROJ2_CMD" "$@"; return $? ;;
            *) pass_through+=("$1"); shift ;;
        esac
    done

    local cmd
    cmd=$(command "$PROJ2_CMD" "${pass_through[@]}")
    local ret=$?
    [[ $ret -ne 0 ]] && return $ret
    [[ -z "$cmd" ]] && return 0

    if (( edit_mode )); then
        print -z -- "$cmd"
        return 0
    fi
    _p2_execute "$cmd"
}

_p2_widget() {
    emulate -L zsh
    setopt local_options
    local saved_buffer="$BUFFER" saved_cursor="$CURSOR"
    BUFFER=""
    zle -I
    local cmd
    cmd=$(command "$PROJ2_CMD" </dev/tty)
    if [[ -n "$cmd" ]]; then
        _p2_execute "$cmd"
    else
        BUFFER="$saved_buffer"
        CURSOR="$saved_cursor"
    fi
    zle reset-prompt
}

zle -N proj2-widget _p2_widget
[[ -n "$PROJ2_BIND" ]] && bindkey "$PROJ2_BIND" proj2-widget

_proj2() {
    local -a projects
    projects=(${(f)"$(command "$PROJ2_CMD" --list 2>/dev/null)"})
    (( ${#projects} )) && _describe 'project' projects
}
compdef _proj2 proj2

alias p2='proj2'
