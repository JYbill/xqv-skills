# 本机 Metal 排查

仅在用户明确指定本次在 Mac 渲染时使用。间隔数秒重复检查，结合渲染进度判断。

```bash
memory_pressure -Q
sysctl vm.swapusage
ps -axo pid,etime,rss,pcpu,comm | grep -i '[b]lender'
ioreg -r -c AGXAccelerator -l | grep -oE '"(Device|Renderer|Tiler) Utilization %"=[0-9]+'
```

检查交换空间用量是否持续上升、是否有并发任务。对照设备名称、Metal 报错、采样进度和 GPU 利用率，必要时对目标进程执行 `sample "$pid" 1` 查看等待位置。单次利用率为零、统计缺失或占用统一内存都不足以判定 GPU 故障。
