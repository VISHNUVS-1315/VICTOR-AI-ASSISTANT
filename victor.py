"""VICTOR: Windows desktop agent command center."""
import ctypes
import json
import math
import os
from pathlib import Path
import queue
import threading
import tkinter as tk
from tkinter import messagebox
from victor_core import plan_task, execute, demo_plan, validate

BG = "#080e0c"
PANEL = "#101b16"
EDGE = "#274938"
GREEN = "#62ec9c"
TEXT = "#d9efe2"
MUTED = "#86a99a"
ROOT = Path.home() / "VictorWorkspace"

class DoomArt(tk.Canvas):
    """Lightweight original vector portrait and animated emerald telemetry."""
    def __init__(self, parent):
        super().__init__(parent, bg="#080e0c", highlightthickness=1,
                         highlightbackground=EDGE, width=330)
        self.angle = 0
        self.bind("<Configure>", lambda _: self.paint())
        self.after(80, self.tick)
    def paint(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 30 or h < 30:
            return
        s = min(w / 360, h / 470)
        ox, oy = w / 2 - 180*s, h / 2 - 235*s
        def pts(coords):
            return [v*s + (ox if i%2==0 else oy) for i,v in enumerate(coords)]
        def poly(coords, fill, outline="", width=1):
            self.create_polygon(*pts(coords), fill=fill, outline=outline, width=width)
        def line(coords, fill, width=1):
            self.create_line(*pts(coords), fill=fill, width=width)
        for i in range(0, 360, 24):
            line([i,0,i,470], "#10221a")
        for i in range(0, 470, 24):
            line([0,i,360,i], "#10221a")
        for r in (105,128,148):
            self.create_oval(*pts([180-r,225-r,180+r,225+r]), outline="#1d4934", width=1)
        self.create_arc(*pts([35,80,325,370]), start=self.angle, extent=63,
                        outline=GREEN, style="arc", width=2, tags="orbit")
        self.create_arc(*pts([50,95,310,355]), start=-self.angle, extent=45,
                        outline="#3d9562", style="arc", width=2, tags="orbit")
        poly([20,450,41,363,91,321,111,286,83,220,91,151,125,101,180,74,
              235,101,269,151,277,220,249,286,269,321,319,363,340,450],
             "#173c29","#356b49",2)
        poly([43,450,75,351,129,320,180,361,231,320,285,351,317,450],
             "#0e261b","#2a4939")
        poly([103,170,137,117,180,99,223,117,257,170,247,248,218,310,
              180,338,142,310,113,248], "#08100e","#315b42",2)
        poly([128,174,151,146,180,132,209,146,232,174,225,231,216,282,
              180,310,144,282,135,231], "#778b82","#a7b8ae",2)
        poly([128,174,180,151,180,221,135,231], "#a6b6af")
        poly([232,174,180,151,180,221,225,231], "#41584e")
        poly([136,193,169,201,168,215,139,209], "#09120e")
        poly([224,193,191,201,192,215,221,209], "#09120e")
        line([141,204,165,210], GREEN, 2)
        line([195,210,219,204], GREEN, 2)
        poly([180,198,166,239,180,249,194,239], "#263a31")
        poly([150,252,180,261,210,252,205,277,180,294,155,277], "#34463f")
        for x in (166,173,180,187,194):
            line([x,264,x,280], "#9aaea4", 1)
        line([180,132,180,151], "#d0ded6")
        poly([42,365,84,337,121,356,108,398,62,414], "#293f36","#617c6d")
        poly([318,365,276,337,239,356,252,398,298,414], "#293f36","#617c6d")
        self.create_oval(*pts([160,372,200,412]), fill="#122e20", outline=GREEN,width=2)
        self.create_oval(*pts([173,385,187,399]), fill=GREEN, outline="")
        self.create_text(*pts([180,28]), text="D O O M   /   C O R E", fill=GREEN,
                         font=("Consolas", 11, "bold"))
        self.create_text(*pts([180,446]), text="S O V E R E I G N   P R O T O C O L",
                         fill=MUTED, font=("Consolas", 9))
    def tick(self):
        self.angle = (self.angle + 3) % 360
        items = self.find_withtag("orbit")
        if len(items) == 2:
            self.itemconfigure(items[0], start=self.angle)
            self.itemconfigure(items[1], start=-self.angle)
        self.after(80, self.tick)

class Victor:
    def __init__(self, root):
        self.root = root
        root.title("VICTOR // Sovereign desktop agent")
        root.geometry("1240x800")
        root.minsize(970,680)
        root.configure(bg=BG)
        self.messages = queue.Queue()
        self.cancel = threading.Event()
        self.plan = None
        self.busy = False
        self.status = tk.StringVar(value="STANDBY  /  LOCAL ENGINE")
        self.model = tk.StringVar(value=os.environ.get("VICTOR_MODEL", "qwen3.5:9b"))
        header = tk.Frame(root, bg=BG)
        header.pack(fill="x", padx=24, pady=(18,12))
        tk.Label(header, text="V I C T O R", font=("Segoe UI", 30,"bold"), bg=BG, fg=GREEN).pack(side="left")
        tk.Label(header, text="  //  DESKTOP INTELLIGENCE", font=("Consolas",11), bg=BG,fg=MUTED).pack(side="left")
        tk.Label(header, textvariable=self.status,font=("Consolas",10,"bold"),bg=BG,fg=GREEN).pack(side="right")
        body = tk.Frame(root,bg=BG)
        body.pack(fill="both",expand=True,padx=24,pady=(0,18))
        rail = tk.Frame(body,bg=PANEL,highlightbackground=EDGE,highlightthickness=1,padx=12,pady=12)
        rail.pack(side="left",fill="y",padx=(0,12))
        self.label(rail,"COMMAND MODULES").pack(anchor="w",pady=(0,12))
        self.label(rail,"01  TASK PLANNER",GREEN).pack(anchor="w",pady=9)
        self.label(rail,"02  EXECUTION CORE").pack(anchor="w",pady=9)
        self.label(rail,"03  FILE WORKSPACE").pack(anchor="w",pady=9)
        self.label(rail,"04  ACCESS CONTROL").pack(anchor="w",pady=9)
        self.label(rail,"LOCAL MODEL").pack(anchor="w",pady=(25,5))
        tk.Entry(rail,textvariable=self.model,width=20,bg=BG,fg=TEXT,insertbackground=GREEN,relief="flat").pack(fill="x",ipady=7)
        self.button(rail,"Open workspace",self.open_workspace).pack(fill="x",pady=(14,5))
        self.button(rail,"Admin console (UAC)",self.admin).pack(fill="x",pady=5)
        self.label(rail,"Access: standard\nAdmin: separate UAC\nNo automatic shell",MUTED).pack(anchor="w",side="bottom",pady=8)
        art = DoomArt(body)
        art.pack(side="right",fill="y",padx=(12,0))
        center = tk.Frame(body,bg=PANEL,highlightbackground=EDGE,highlightthickness=1,padx=15,pady=15)
        center.pack(side="left",fill="both",expand=True)
        self.label(center,"01  /  DEFINE MISSION",GREEN).pack(anchor="w")
        self.task = self.box(center,4)
        self.task.pack(fill="x",pady=(8,8))
        self.task.insert("1.0","Create a Python project folder with a README and a hello.py file.")
        bar = tk.Frame(center,bg=PANEL)
        bar.pack(fill="x",pady=(0,12))
        self.plan_btn = self.button(bar,"Generate rough plan",self.generate,True)
        self.plan_btn.pack(side="left")
        self.demo_btn = self.button(bar,"Load demo",self.demo)
        self.demo_btn.pack(side="left",padx=8)
        self.label(center,"02  /  REVIEW PROPOSED OUTPUT",GREEN).pack(anchor="w")
        self.preview = self.box(center,12)
        self.preview.pack(fill="both",expand=True,pady=(8,8))
        self.preview.configure(state="disabled")
        controls = tk.Frame(center,bg=PANEL)
        controls.pack(fill="x",pady=(0,12))
        self.approve = self.button(controls,"Approve & implement",self.implement,True)
        self.approve.pack(side="left")
        self.approve.configure(state="disabled")
        self.stop = self.button(controls,"Stop after current step",self.cancel.set)
        self.stop.pack(side="left",padx=8)
        self.stop.configure(state="disabled")
        self.label(center,"03  /  EXECUTION TELEMETRY",GREEN).pack(anchor="w")
        self.logbox = self.box(center,7)
        self.logbox.pack(fill="both",pady=(8,0))
        self.logbox.configure(state="disabled")
        self.log("Ready. Generate a plan or load the demo. No actions run before approval.")
        root.after(100,self.poll)
    def label(self,parent,text,color=MUTED):
        return tk.Label(parent,text=text,bg=PANEL,fg=color,font=("Consolas",10),justify="left")
    def box(self,parent,height):
        return tk.Text(parent,height=height,bg=BG,fg=TEXT,insertbackground=GREEN,relief="flat",
                       wrap="word",padx=10,pady=9,font=("Consolas",10),undo=True)
    def button(self,parent,text,command,primary=False):
        return tk.Button(parent,text=text,command=command,bg=GREEN if primary else "#21392d",
                         fg=BG if primary else TEXT,activebackground="#a2f5c3",activeforeground=BG,
                         disabledforeground="#647e6f",relief="flat",padx=11,pady=8,
                         cursor="hand2",font=("Segoe UI",10,"bold"))
    def log(self,text):
        self.logbox.configure(state="normal")
        self.logbox.insert("end",str(text)+"\n")
        self.logbox.see("end")
        self.logbox.configure(state="disabled")
    def display(self,plan):
        self.plan = plan
        self.preview.configure(state="normal")
        self.preview.delete("1.0","end")
        self.preview.insert("1.0",json.dumps(plan,ensure_ascii=False,indent=2))
        self.preview.configure(state="disabled")
        self.approve.configure(state="normal" if plan["steps"] else "disabled")
    def set_busy(self,value):
        self.busy = value
        state = "disabled" if value else "normal"
        self.plan_btn.configure(state=state)
        self.demo_btn.configure(state=state)
        self.approve.configure(state="normal" if not value and self.plan and self.plan["steps"] else "disabled")
    def generate(self):
        if self.busy: return
        task, model = self.task.get("1.0","end").strip(), self.model.get()
        self.display({"summary":"Generating a new plan...","steps":[]})
        self.set_busy(True)
        self.status.set("PLANNING  /  OLLAMA")
        def work():
            try: self.messages.put(("plan",plan_task(task,model,ROOT)))
            except Exception as e: self.messages.put(("error","Planning failed: "+str(e)))
        threading.Thread(target=work,daemon=True).start()
    def demo(self):
        if self.busy: return
        self.display(validate(demo_plan(),ROOT))
        self.status.set("PREVIEW  /  AWAITING APPROVAL")
    def implement(self):
        if self.busy or not self.plan or not self.plan["steps"]: return
        if not messagebox.askyesno("Approve mission","Execute the exact reviewed plan?\nNew files will be created only inside:\n"+str(ROOT)):
            return
        plan = self.plan
        self.plan = None
        self.set_busy(True)
        self.cancel.clear()
        self.stop.configure(state="normal")
        self.status.set("EXECUTING  /  APPROVED")
        def work():
            try:
                done = execute(plan,ROOT,lambda text:self.messages.put(("log",text)),self.cancel.is_set)
                self.messages.put(("done",done))
            except Exception as e: self.messages.put(("error","Execution stopped: "+str(e)+"; prior changes may remain."))
        threading.Thread(target=work,daemon=True).start()
    def poll(self):
        try:
            while True:
                kind,data = self.messages.get_nowait()
                if kind=="log": self.log(data)
                elif kind=="plan":
                    self.display(data)
                    self.set_busy(False)
                    self.status.set("PREVIEW  /  AWAITING APPROVAL")
                elif kind in ("done","error"):
                    self.set_busy(False)
                    self.stop.configure(state="disabled")
                    self.status.set("ERROR" if kind=="error" else ("COMPLETE" if data else "STOPPED"))
                    self.log(data if kind=="error" else ("Mission finished." if data else "Mission stopped."))
        except queue.Empty: pass
        self.root.after(100,self.poll)
    def open_workspace(self):
        try:
            ROOT.mkdir(parents=True,exist_ok=True)
            if os.name=="nt": os.startfile(str(ROOT))
            else: self.log(str(ROOT))
        except OSError as e: self.log(str(e))
    def admin(self):
        if os.name!="nt":
            messagebox.showinfo("Admin","Windows required.")
            return
        if not messagebox.askyesno("Administrator console","Open a separate elevated PowerShell using Windows UAC?\nCommands must be typed by you; Victor cannot control this console."):
            return
        exe = str(Path(os.environ.get("SystemRoot",r"C:\Windows"))/"System32"/"WindowsPowerShell"/"v1.0"/"powershell.exe")
        try:
            result=ctypes.windll.shell32.ShellExecuteW(None,"runas",exe,None,None,1)
            if result <= 32: self.log("Admin console declined or could not launch.")
            else: self.log("Elevated console launch requested. Agent remains standard.")
        except Exception as e: self.log(str(e))

if __name__=="__main__":
    root=tk.Tk()
    app=Victor(root)
    root.mainloop()
