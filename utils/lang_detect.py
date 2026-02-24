def detect_language(code: str) -> str:
    text = code.lower()

    if "def " in text and "import " in text:
        return "Python"
    if "console.log" in text or "function " in text or "=> " in text:
        return "JavaScript/TypeScript"
    if "public static void main" in text or "system.out" in text:
        return "Java"
    if "using " in text and "namespace " in text:
        return "C#"
    if "package main" in text and "func " in text:
        return "Go"
    if "fn " in text and "let " in text:
        return "Rust"
    if "select " in text and " from " in text:
        return "SQL"
    if "#!/bin/bash" in text or "echo " in text and "$" in text:
        return "Bash"
    if "<html" in text or "<div" in text:
        return "HTML"
    if "int main" in text or "#include" in text:
        return "C/C++"

    return "Unknown"
