from datetime import date
from pathlib import Path
import typer
from rich import print
from .paths import application_root
from .config import load_config
from .collectors.manual import collect as manual
from .collectors.kbo_html import collect as kbo
from .services.pipeline import run
from .services.prompt_builder import build_prompt, choose_theme
app=typer.Typer(no_args_is_help=True); ROOT=application_root()
def result(date_value,input_path): return manual(input_path) if input_path else kbo(date.fromisoformat(date_value) if date_value else date.today())
@app.command()
def build(date_value:str|None=typer.Option(None,"--date"),input_path:Path|None=typer.Option(None,"--input"),config_path:Path=typer.Option(ROOT/"config.yaml","--config")):
    p=run(result(date_value,input_path),load_config(config_path),ROOT,True); print(f"[green]완료:[/green] {p}")
@app.command()
def compose(input_path:Path=typer.Option(...,"--input"),background:Path=typer.Option(...,"--background"),config_path:Path=typer.Option(ROOT/"config.yaml","--config")):
    p=run(manual(input_path),load_config(config_path),ROOT,False,background); print(f"[green]완료:[/green] {p}")
@app.command()
def prompt(input_path:Path=typer.Option(...,"--input"),config_path:Path=typer.Option(ROOT/"config.yaml","--config")):
    r=manual(input_path); c=load_config(config_path); print(build_prompt(r,choose_theme(r.date,c["design"]["themes"])))
