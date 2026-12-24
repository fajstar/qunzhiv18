#!/bin/bash
# 云端每日巡检（2026-12-25 起，cron 08:00）
LOG=/home/ubuntu/research_api/cloud_daily.log
{
  echo "==== $(date '+%F %T %Z') ===="
  echo "[health] $(curl -s -m 10 http://127.0.0.1:5030/health)"
  echo "[n_tools] $(curl -s -m 10 'http://127.0.0.1:5030/tools?key=qunzhi2026' | grep -o '"name"' | wc -l)"
  echo "[service] $(systemctl is-active qunzhi-research-api) | [nginx] $(systemctl is-active nginx)"
  echo "[procs] $(pgrep -af 'train_verifier|overnight_batch|novelty_eval' | grep -v grep | tr '\n' ';')"
  echo "[disk] $(df -h / | tail -1)"
  echo "[mem] $(free -m | sed -n 2p)"
} >> "$LOG" 2>&1
