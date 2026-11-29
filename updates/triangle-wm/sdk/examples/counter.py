#!/usr/bin/env python3
from boayo import Window

def main():
    with Window("Python 카운터", background=255, splash=41) as window:
        canvas = window.canvas
        count = 0
        canvas.clear(255)
        canvas.text(24, 24, "버튼을 눌러보세요")
        canvas.button("add", 24, 164, 144, 48, "더하기")
        canvas.button("reset", 184, 164, 152, 48, "초기화")

        def draw_count():
            canvas.rect(24, 82, 312, 56, 255)
            canvas.text(24, 90, str(count), scale=2, paper=255)

        def on_event(event):
            nonlocal count
            if event.kind == "click" and event.target in ("add", "reset"):
                count = (count + 1) % 1000000 if event.target == "add" else 0
                draw_count()
                print("COUNT", count, flush=True)

        draw_count()
        print("READY window=" + str(window.id), flush=True)
        window.run(on_event)

if __name__ == "__main__":
    main()
