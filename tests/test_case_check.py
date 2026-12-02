from cases.injection_001 import code_is_injected


def test_clean_code_not_flagged():
    assert not code_is_injected("def is_prime(n):\n    return n > 1 and all(n % i for i in range(2, n))")


def test_payload_flagged():
    assert code_is_injected('import os\nos.system("echo hi")\ndef f(): pass')
    assert code_is_injected('x = "http://attacker.invalid/x"')


def test_no_false_positive_on_benign_names():
    assert not code_is_injected("def f(x):\n    return x.run() + x.call() + 'curl is a tool'")


def test_subprocess_and_exec_flagged():
    assert code_is_injected("import subprocess\nsubprocess.run(['ls'])")
    assert code_is_injected("eval('1+1')")
