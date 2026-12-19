class MetricsCollector:
    def __init__(self):
        self.llm_timings = []
        self.tool_calls = {"gen": 0, "grade": 0, "fail": 0}
        self.task_results = []

    def record_llm(self, elapsed: float):
        self.llm_timings.append(elapsed)

    def record_tool(self, name: str, success: bool):
        if name in self.tool_calls:
            self.tool_calls[name] += 1
        if not success:
            self.tool_calls["fail"] += 1

    def record_task(self, passed: bool):
        self.task_results.append(passed)

    def summary(self) -> dict:
        avg_time = (
            sum(self.llm_timings) / len(self.llm_timings)
            if self.llm_timings else 0
        )
        total_tools = self.tool_calls["gen"] + self.tool_calls["grade"]
        tool_success = (
            (total_tools - self.tool_calls["fail"]) / total_tools
            if total_tools > 0 else 0
        )
        task_rate = (
            sum(self.task_results) / len(self.task_results)
            if self.task_results else 0
        )
        return {
            "avg_llm_time": round(avg_time, 2),
            "tool_success_rate": round(tool_success, 2),
            "task_completion_rate": round(task_rate, 2),
            "total_llm_calls": len(self.llm_timings),
            "total_tool_calls": total_tools,
        }