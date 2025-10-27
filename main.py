import threading
import time
import os
import sys
from server import start_server, SERVER_DIR

commands = {}
VERSION = "1.0.0"

def command(name, desc=""):
    def decorator(func):
        commands[name] = {"func": func, "desc": desc}
        return func
    return decorator

@command("version", "Show program version")
def version():
    print(f"\nLocalDrive CLI version {VERSION}\n")

@command("exit", "Exit the program")
def exit_program():
    print("Shutting down server...")
    from server import shutdown_server
    shutdown_server()
    print("Exiting...")
    sys.exit(0)

@command("help", "Show this help menu")
def help():
    print("\n=== Available Commands ===")
    for name, data in sorted(commands.items()):
        print(f"{name:<14} - {data['desc']}")

@command("list", "List files in the shared folder")
def listFiles():
    print("Files in shared folder:")
    for f in os.listdir(SERVER_DIR):
        print(f" - {f}")

@command("delete", "Delete a file from the shared folder")
def deleteFile(filename):
    path = os.path.join(SERVER_DIR, filename)
    if os.path.exists(path):
        os.remove(path)
        print(f"🗑 Deleted: {filename}")
    else:
        print("File not found.")

@command("start", "Start the file server")
def startServer():
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()
    print("Server started in background thread.")

def cli_loop():
    print(f"Welcome to LocalDrive CLI v{VERSION}!")
    print("Type 'help' to see available commands, 'start' to initiate your local file server.\n")

    prompt = "LocalDrive> "

    while True:
        try:
            cmd = input(prompt).strip().lower()
            if cmd in ("exit", "quit"):
                print("Exiting...")
                break
            elif cmd in commands:
                try:
                    commands[cmd]["func"]()
                except Exception as e:
                    print(f"⚠️ Error while running '{cmd}': {e}")
            elif cmd == "":
                continue
            else:
                print("Unknown command. Type 'help' to see all options.")
        except KeyboardInterrupt:
            print()  # Just print a newline to keep things tidy
            continue
        except EOFError:
            break

if __name__ == "__main__":
    cli_loop()
