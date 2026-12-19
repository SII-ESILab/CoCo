# Shared Linux service management for the two Studio entry points.
# A PID alone is not an identity. Only stop a process group started by this
# controller with the same start time and service token.
studio_config() {
  local backend="$1"
  VLLM_PORT="${COAP_VLLM_PORT:-8878}"
  VLLM_MODEL="${COAP_VLLM_MODEL:-gpt-roam-qwen}"
  if [[ $backend == citynav ]]; then
    RUN_DIR="${STUDIO_RUN_DIR:-$CITYNAV_EDEN_ROOT/run/studio}"
    RENDER_PORT="${COAP_RENDER_PORT:-8771}"
    WEB_PORT="${COAP_WEB_PORT:-8790}"
    RENDER_HEALTH="/eden/health"
  else
    RUN_DIR="${ABOTN_RUN_DIR:-$CITYNAV_EDEN_ROOT/run/abotn_studio}"
    RENDER_PORT="${ABOTN_RENDER_PORT:-7036}"
    WEB_PORT="${ABOTN_WEB_PORT:-8792}"
    RENDER_HEALTH="/ping"
  fi
  for port in "$VLLM_PORT" "$RENDER_PORT" "$WEB_PORT"; do
    [[ $port =~ ^[1-9][0-9]{0,4}$ ]] && ((port < 65536)) || { echo "Invalid TCP port $port" >&2; return 2; }
  done
  mkdir -p "$RUN_DIR/logs"
  declare -gA STUDIO_PORT=([render]="$RENDER_PORT" [vllm]="$VLLM_PORT" [web]="$WEB_PORT")
  declare -gA STUDIO_PATH=([render]="$RENDER_HEALTH" [vllm]="/v1/models" [web]="/api/status")
  declare -gA STUDIO_WAIT=([render]="${STUDIO_WAIT_RENDER_S:-120}" [vllm]="${STUDIO_WAIT_VLLM_S:-240}" [web]="${STUDIO_WAIT_WEB_S:-60}")
}

studio_probe() {
  curl --noproxy '*' -fs --max-time 3 "http://127.0.0.1:${STUDIO_PORT[$1]}${STUDIO_PATH[$1]}" > /dev/null
}

studio_start_ticks() {
  # A process can exit during polling. The parenthesized name may contain spaces.
  awk '{sub(/^.*\) /, ""); print $20}' "/proc/$1/stat" 2>/dev/null
}

studio_owned_pid() {
  local pid born token file="$RUN_DIR/$1.pid"
  [[ -s $file ]] && read -r pid born token < "$file" || return 1
  [[ $pid =~ ^[1-9][0-9]+$ && $token && -r /proc/$pid/environ ]] || return 1
  [[ $born =~ ^[0-9]+$ && $(studio_start_ticks "$pid") == "$born" ]] || return 1
  grep -zFxq "COCO_STUDIO_TOKEN=$token" "/proc/$pid/environ" 2>/dev/null || return 1
  echo "$pid"
}

studio_command() {
  local backend=$1 service=$2
  case "$service" in
    render)
      if [[ $backend == citynav ]]; then
        cmd=(env CITYNAV_UE_INSTANCE="${CITYNAV_UE_INSTANCE:-studio_$RENDER_PORT}"
             bash tools/visual/run.sh --native --photo-gpu "${COAP_RENDER_GPU:-0}" --port "$RENDER_PORT")
      else
        cmd=(bash scripts/run_abotn_render_server.sh)
      fi ;;
    vllm)
      cmd=(bash scripts/serve_vllm.sh --gpu "${COAP_VLLM_GPU:-1}" --port "$VLLM_PORT"
           --name "$VLLM_MODEL" --model "${COAP_VLLM_MODEL_PATH:-Qwen/Qwen2.5-VL-7B-Instruct}"
           --max-len "${COAP_VLLM_MAX_LEN:-8192}" --gpu-util "${COAP_VLLM_GPU_UTIL:-0.45}") ;;
    web)
      local url="http://127.0.0.1:$VLLM_PORT/v1" render="http://127.0.0.1:$RENDER_PORT"
      if [[ $backend == citynav ]]; then
        cmd=(env COAP_RENDER_ENDPOINT="$render" COAP_VLM_URL="$url" COAP_VLM_MODEL="$VLLM_MODEL"
             bash scripts/run_web_studio.sh)
      else
        cmd=(env PYTHONPATH="$CITYNAV_EDEN_ROOT/social/python:$PYTHONPATH"
             "$EDEN_PY" -m abotn_bench.web.server --host "${ABOTN_WEB_HOST:-127.0.0.1}" --port "$WEB_PORT"
             --render-url "$render/render_gs" --device "${ABOTN_BASELINE_DEVICE:-cuda:0}"
             --vlm-url "$url" --vlm-model "$VLLM_MODEL")
      fi ;;
  esac
}

studio_stop() {
  local service="$1" pid
  if ! pid=$(studio_owned_pid "$service"); then
    echo "No managed $service process"
    return 0
  fi
  kill -TERM -- "-$pid" 2>/dev/null || true
  for ((i=0;i<30;i++)); do
    studio_owned_pid "$service" >/dev/null || break
    sleep 0.5
  done
  if [[ $(studio_owned_pid "$service" || true) == "$pid" ]]; then
    kill -KILL -- "-$pid" 2>/dev/null || true
  fi
  rm -f -- "$RUN_DIR/$service.pid"
  echo "Stopped $service (pid $pid)"
}

studio_start() {
  local backend=$1 service=$2 port=${STUDIO_PORT[$2]} logfile="$RUN_DIR/logs/$2.log"
  local -a cmd
  local pid born token deadline
  if studio_probe "$service"; then
    echo "$service is online at port $port"
    return 0
  fi
  if studio_owned_pid "$service" >/dev/null || (exec 3<>"/dev/tcp/127.0.0.1/$port") 2>/dev/null; then
    echo "$service already starting or port $port in use. Check $logfile" >&2
    return 1
  fi
  studio_command "$backend" "$service"
  token=$(cat /proc/sys/kernel/random/uuid)
  setsid env COCO_STUDIO_TOKEN="$token" "${cmd[@]}" > "$logfile" 2>&1 </dev/null &
  pid=$!
  if ! born=$(studio_start_ticks "$pid") || [[ ! $born =~ ^[0-9]+$ ]]; then
    echo "The $service process exited during launch. See $logfile" >&2
    return 1
  fi
  printf '%s %s %s\n' "$pid" "$born" "$token" > "$RUN_DIR/$service.pid"
  deadline=$((SECONDS+STUDIO_WAIT[$service]))
  while (( SECONDS < deadline )) && kill -0 "$pid" 2>/dev/null; do
    if studio_probe "$service"; then
      echo "$service online at http://127.0.0.1:$port (pid $pid)"
      return 0
    fi
    sleep 1
  done
  echo "Could not start $service. See $logfile" >&2
  tail -n 15 "$logfile" >&2
  studio_stop "$service"
  return 1
}

studio_main() {
  local backend=$1 action=${2:-status} target=all with_vllm=0 lines=40 service state pid
  local -a services
  shift
  if (($#)); then shift; fi
  for opt in "$@"; do
    case "$opt" in
      all|render|web|vllm) target=$opt ;;
      --with-vllm) with_vllm=1 ;;
      --no-vllm) with_vllm=0 ;;
      *) if [[ $action == logs && $opt =~ ^[0-9]+$ ]]; then lines=$opt; else echo "Unknown option $opt" >&2; return 2; fi ;;
    esac
  done
  case "$action" in
    start|stop|kill|restart|status|logs) ;;
    *) echo "Usage: $0 {start|stop|restart|status|logs} [all|render|vllm|web] [--with-vllm] [lines]"
       [[ $action == -h || $action == --help || $action == help ]] && return 0
       return 2 ;;
  esac
  studio_config "$backend"
  services=("$target")
  if [[ $target == all ]]; then
    services=(render vllm web)
    if [[ $with_vllm == 0 && ( $action == start || $action == restart ) ]]; then services=(render web); fi
  fi
  if [[ $action == stop || $action == kill || $action == restart ]]; then
    for ((index=${#services[@]}-1;index>=0;index--)); do studio_stop "${services[index]}"; done
  fi
  for service in "${services[@]}"; do
    case "$action" in
      start|restart) studio_start "$backend" "$service" ;;
      status)
        pid=$(studio_owned_pid "$service" || true)
        if studio_probe "$service"; then state=online; elif [[ $pid ]]; then state=starting; else state=offline; fi
        printf '%-9s %-6s %-10s managed-pid=%s\n' "$service" "${STUDIO_PORT[$service]}" "$state" "${pid:--}" ;;
      logs) if [[ -e $RUN_DIR/logs/$service.log ]]; then tail -n "$lines" "$RUN_DIR/logs/$service.log"; fi ;;
    esac
  done
}
