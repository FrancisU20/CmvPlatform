set -eu

stack="cmv-dev-app"

if marker="$(aws cloudformation describe-stacks --stack-name "$stack" --query 'Stacks[0].Outputs[?OutputKey==`IdentityCutoverPrepared`].OutputValue | [0]' --output text 2>&1)"; then
  printf '%s\n' "$marker"
  exit 0
fi

case "$marker" in
  *"(ValidationError)"*"Stack with id $stack does not exist"*)
    printf 'absent\n'
    ;;
  *)
    printf '%s\n' "$marker" >&2
    exit 1
    ;;
esac
