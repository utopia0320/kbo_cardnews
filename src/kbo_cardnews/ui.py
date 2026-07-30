from __future__ import annotations

import shutil
import threading
import os
from datetime import date, datetime
from pathlib import Path
from tkinter import END, StringVar, Tk, filedialog, messagebox
from tkinter import ttk

from PIL import Image, ImageTk

from .collectors.kbo_html import collect
from .config import load_config
from .paths import application_root
from .services.pipeline import run

TEAMS = ("KIA", "삼성", "LG", "두산", "KT", "SSG", "롯데", "한화", "NC", "키움")
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}


class CardNewsApp:
    def __init__(self, root: Tk) -> None:
        self.root = root
        self.project_root = application_root()
        self.backgrounds_dir = self.project_root / "assets" / "backgrounds"
        self.preview_image: ImageTk.PhotoImage | None = None
        self.last_output: Path | None = None

        self.root.title("KBO 카드뉴스 생성기")
        self.root.geometry("1180x780")
        self.root.minsize(1040, 700)

        self.date_var = StringVar(value=date.today().isoformat())
        self.asset_target_var = StringVar(value="전체 배경")
        self.logo_team_var = StringVar(value=TEAMS[0])
        self.status_var = StringVar(value="생성할 날짜를 입력한 뒤 버튼을 눌러주세요.")

        self._build_layout()
        self.refresh_assets()
        self.show_latest_image()

    def _build_layout(self) -> None:
        container = ttk.Frame(self.root, padding=18)
        container.pack(fill="both", expand=True)
        container.columnconfigure(0, weight=1)
        container.columnconfigure(1, weight=2)
        container.rowconfigure(1, weight=1)

        generate_frame = ttk.LabelFrame(container, text="카드뉴스 생성", padding=14)
        generate_frame.grid(row=0, column=0, sticky="ew", padx=(0, 12), pady=(0, 12))
        ttk.Label(generate_frame, text="결과 날짜 (YYYY-MM-DD)").grid(row=0, column=0, sticky="w")
        ttk.Entry(generate_frame, textvariable=self.date_var, width=18).grid(row=1, column=0, sticky="w", pady=(5, 10))
        self.generate_button = ttk.Button(generate_frame, text="경기 결과 이미지 생성", command=self.generate)
        self.generate_button.grid(row=2, column=0, sticky="ew")
        ttk.Label(generate_frame, textvariable=self.status_var, wraplength=310).grid(row=3, column=0, sticky="w", pady=(10, 0))

        asset_frame = ttk.LabelFrame(container, text="이미지 자산 관리", padding=14)
        asset_frame.grid(row=1, column=0, sticky="nsew", padx=(0, 12))
        asset_frame.columnconfigure(0, weight=1)
        ttk.Label(asset_frame, text="카드 배경 저장 위치").grid(row=0, column=0, sticky="w")
        targets = ("전체 배경", "기본 카드 배경", "취소 카드 배경", *TEAMS)
        ttk.Combobox(asset_frame, textvariable=self.asset_target_var, values=targets, state="readonly").grid(row=1, column=0, sticky="ew", pady=(4, 8))
        ttk.Button(asset_frame, text="카드 배경 이미지 추가", command=self.upload_background).grid(row=2, column=0, sticky="ew")

        ttk.Separator(asset_frame).grid(row=3, column=0, sticky="ew", pady=16)
        ttk.Label(asset_frame, text="팀 로고 저장 위치").grid(row=4, column=0, sticky="w")
        ttk.Combobox(asset_frame, textvariable=self.logo_team_var, values=TEAMS, state="readonly").grid(row=5, column=0, sticky="ew", pady=(4, 8))
        ttk.Button(asset_frame, text="팀 로고(rogo.png) 교체", command=self.upload_logo).grid(row=6, column=0, sticky="ew")

        self.asset_summary = ttk.Treeview(asset_frame, columns=("kind", "count"), show="headings", height=12)
        self.asset_summary.heading("kind", text="폴더")
        self.asset_summary.heading("count", text="이미지 수")
        self.asset_summary.column("kind", width=180)
        self.asset_summary.column("count", width=80, anchor="center")
        self.asset_summary.grid(row=7, column=0, sticky="nsew", pady=(16, 0))

        preview_frame = ttk.LabelFrame(container, text="생성 결과 미리보기", padding=12)
        preview_frame.grid(row=0, column=1, rowspan=2, sticky="nsew")
        preview_frame.columnconfigure(0, weight=1)
        preview_frame.rowconfigure(0, weight=1)
        self.preview_label = ttk.Label(preview_frame, text="아직 생성된 이미지가 없습니다.", anchor="center")
        self.preview_label.grid(row=0, column=0, sticky="nsew")
        preview_actions = ttk.Frame(preview_frame)
        preview_actions.grid(row=1, column=0, sticky="e", pady=(10, 0))
        self.open_output_button = ttk.Button(preview_actions, text="결과 폴더 열기", command=self.open_output_folder, state="disabled")
        self.open_output_button.pack(side="left", padx=(0, 8))
        ttk.Button(preview_actions, text="최근 생성 이미지 새로고침", command=self.show_latest_image).pack(side="left")

    def generate(self) -> None:
        try:
            target_date = date.fromisoformat(self.date_var.get().strip())
        except ValueError:
            messagebox.showerror("날짜 형식 오류", "날짜를 YYYY-MM-DD 형식으로 입력해 주세요.")
            return

        self.generate_button.configure(state="disabled")
        self.status_var.set(f"{target_date:%Y-%m-%d} 경기 결과를 수집하고 이미지를 생성하는 중입니다.")
        threading.Thread(target=self._generate_in_background, args=(target_date,), daemon=True).start()

    def _generate_in_background(self, target_date: date) -> None:
        try:
            result = collect(target_date)
            output = run(result, load_config(self.project_root / "config.yaml"), self.project_root, generate_ai=True)
        except Exception as error:
            self.root.after(0, lambda: self._generation_failed(str(error)))
            return

        self.root.after(0, lambda: self._generation_succeeded(Path(output)))

    def _generation_succeeded(self, output: Path) -> None:
        self.generate_button.configure(state="normal")
        self.last_output = output
        self.open_output_button.configure(state="normal")
        self.status_var.set(f"생성 완료: {output}")
        self.show_image(output)
        messagebox.showinfo("생성 완료", f"이미지가 생성되었습니다.\n\n저장 위치:\n{output}\n\n'결과 폴더 열기' 버튼으로 바로 확인할 수 있습니다.")

    def _generation_failed(self, error: str) -> None:
        self.generate_button.configure(state="normal")
        if "경기 결과를 찾을 수 없습니다" in error:
            self.status_var.set("선택한 날짜에 확인 가능한 경기 결과가 없습니다.")
            messagebox.showwarning(
                "경기 결과 없음",
                "선택한 날짜에 확인 가능한 KBO 경기 결과가 없습니다.\n\n"
                "- 월요일·비시즌·우천 취소만 있는 날인지 확인해 주세요.\n"
                "- 아직 경기가 종료되었거나 결과가 공식 사이트에 반영되지 않았을 수 있습니다.\n"
                "- 날짜를 다시 확인한 뒤 재시도해 주세요.",
            )
            return

        self.status_var.set("생성에 실패했습니다. 오류 내용을 확인해 주세요.")
        messagebox.showerror("이미지 생성 실패", error)

    def upload_background(self) -> None:
        source = self._choose_image()
        if source is None:
            return

        target_dir = self._background_target_dir()
        target_dir.mkdir(parents=True, exist_ok=True)
        destination = self._unique_path(target_dir, source.name)
        shutil.copy2(source, destination)
        self.refresh_assets()
        self.status_var.set(f"배경 이미지를 추가했습니다: {destination.name}")

    def upload_logo(self) -> None:
        source = self._choose_image()
        if source is None:
            return

        destination = self.backgrounds_dir / self.logo_team_var.get() / "rogo.png"
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        self.refresh_assets()
        self.status_var.set(f"{self.logo_team_var.get()} 로고를 저장했습니다.")

    def _choose_image(self) -> Path | None:
        selected = filedialog.askopenfilename(
            title="이미지 선택",
            filetypes=[("이미지 파일", "*.png *.jpg *.jpeg *.webp")],
        )
        return Path(selected) if selected else None

    def _background_target_dir(self) -> Path:
        target = self.asset_target_var.get()
        folders = {
            "전체 배경": "fullbackground",
            "기본 카드 배경": "default",
            "취소 카드 배경": "cancel",
        }
        return self.backgrounds_dir / folders.get(target, target)

    def _unique_path(self, directory: Path, filename: str) -> Path:
        candidate = directory / filename
        if not candidate.exists():
            return candidate
        return directory / f"{candidate.stem}_{datetime.now():%Y%m%d%H%M%S}{candidate.suffix}"

    def refresh_assets(self) -> None:
        for item in self.asset_summary.get_children():
            self.asset_summary.delete(item)

        folders = ("fullbackground", "default", "cancel", *TEAMS)
        for folder in folders:
            directory = self.backgrounds_dir / folder
            image_count = len([path for path in directory.glob("*") if path.suffix.lower() in IMAGE_EXTENSIONS and path.name.lower() != "rogo.png"]) if directory.exists() else 0
            logo = " + 로고" if (directory / "rogo.png").exists() else ""
            self.asset_summary.insert("", END, values=(folder, f"{image_count}{logo}"))

    def show_latest_image(self) -> None:
        output_dir = self.project_root / "output"
        images = sorted(output_dir.glob("**/KBO_RESULT_*.png"), key=lambda path: path.stat().st_mtime, reverse=True)
        if images:
            self.last_output = images[0]
            self.open_output_button.configure(state="normal")
            self.show_image(images[0])

    def open_output_folder(self) -> None:
        if self.last_output is None:
            return
        os.startfile(self.last_output.parent)

    def show_image(self, path: Path) -> None:
        image = Image.open(path).convert("RGB")
        image.thumbnail((680, 670), Image.Resampling.LANCZOS)
        self.preview_image = ImageTk.PhotoImage(image)
        self.preview_label.configure(image=self.preview_image, text="")


def launch() -> None:
    root = Tk()
    CardNewsApp(root)
    root.mainloop()
