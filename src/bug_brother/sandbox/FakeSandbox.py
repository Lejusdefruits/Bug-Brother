class FakeExecResult:

  def __init__(
      self,
      stdout="",
      stderr="",
      timed_out=False,
      truncated=False,
      final_answer=None,
      error=None,
  ):
    self.stdout = stdout
    self.stderr = stderr
    self.timed_out = timed_out
    self.truncated = truncated
    self.final_answer = final_answer
    self.error = error


class FakeSandbox:

  def __init__(self, config=None, mcp=None):
    pass

  def execute(self, code: str) -> FakeExecResult:
    print(f"\n[FAKE SANDBOX] Code recu du LLM a executer :\n{code}\n")

    try:
      local_scope = {}
      exec(code, {}, local_scope)
      return FakeExecResult(
          stdout="Execution simulee avec succes par la Fake Sandbox."
      )
    except Exception as e:
      return FakeExecResult(error=str(e), stderr=str(e))

  def manual(self) -> str:
    return (
        "### Manuel de la Fake Sandbox\nOutils disponibles : read_file(),"
        " search_code(), run_tests(), final_answer(answer)"
    )

  def close(self):
    pass