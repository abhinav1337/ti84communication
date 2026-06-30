import sys
import threading
import time

import serial
from serial.tools import list_ports


def choose_port() -> str:
    ports = list(list_ports.comports())
    if not ports:
        raise RuntimeError(
            "no serial ports found!!!"
        )

    print("Available serial ports:")
    for i, p in enumerate(ports):
        print(f"  [{i}] {p.device} — {p.description}")

    while True:
        raw = input("Choose a port number: ").strip()
        try:
            index = int(raw)
            return ports[index].device
        except (ValueError, IndexError):
            print("enter a valid index number from the list above.")


def reader(ser: serial.Serial, stop: threading.Event) -> None:
    pending = bytearray()

    while not stop.is_set():
        try:
            chunk = ser.read(64)
        except serial.SerialException as exc:
            print(f"\nserial read failed: {exc}")
            stop.set()
            return

        if not chunk:
            continue

        pending.extend(chunk)
        while b"\n" in pending:
            raw, _, pending = pending.partition(b"\n")
            text = raw.decode("ascii", errors="replace").strip()
            if not text:
                continue

            print(f"\nCalculator -> {text}")
            if text.startswith("PING "):
                number = text[5:]
                reply = f"PONG {number}  PC-OK\n".encode("ascii")
                ser.write(reply)
                ser.flush()
                print(f"PC -> {reply.decode().strip()}")
            print("> ", end="", flush=True)


def main() -> None:
    port = choose_port()
    print(f"opening {port} at 115200 baud...")

    with serial.Serial(port, 115200, timeout=0.1) as ser:
        # Some serial drivers reset/control-line state on open; give the
        # calculator's USB event loop a moment to finish configuring.
        time.sleep(0.5)
        ser.write(b"HELLO FROM PC\n")
        ser.flush()

        stop = threading.Event()
        worker = threading.Thread(target=reader, args=(ser, stop), daemon=True)
        worker.start()

        print("sucessfully connected. hit ENTER on the calculator to send PING.")
        print("enter /quit to exit.")

        try:
            while not stop.is_set():
                text = input("> ").strip()
                if text == "/quit":
                    break
                if text:
                    ser.write((text[:55] + "\n").encode("ascii", errors="replace"))
                    ser.flush()
        except (KeyboardInterrupt, EOFError):
            pass
        finally:
            stop.set()
            worker.join(timeout=0.5)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)
