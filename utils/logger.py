def log(message, env=None):

    if env is not None:
        print(f"[{env.now:.1f}] {message}")
    else:
        print(message)
