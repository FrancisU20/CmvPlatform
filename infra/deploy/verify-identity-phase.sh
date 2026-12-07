set -eu

phase="$1"
marker="$2"
stacks="$3"

case "$phase:$marker" in
  prepare:None|prepare:true)
    [[ "$stacks" == *cmv-dev-identity* && "$stacks" == *cmv-dev-app* ]]
    ;;
  activate:true)
    [[ "$stacks" == *cmv-dev-identity* && "$stacks" == *cmv-dev-app* ]]
    ;;
  activate:false)
    ;;
  pause:false|pause:paused)
    [[ "$stacks" == "cmv-dev-app" ]]
    ;;
  restore:paused|restore:None)
    [[ "$stacks" == "cmv-dev-identity cmv-dev-app" ]]
    ;;
  *)
    printf '%s\n' "Identity phase '$phase' cannot run from marker '$marker'." >&2
    exit 1
    ;;
esac
