import os
import math
from dataclasses import dataclass, field
from typing import Dict, Optional

from PySide6.QtCore import Qt, QObject, Signal, QRunnable, QThreadPool
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QPushButton,
    QLabel,
    QTreeWidget,
    QTreeWidgetItem,
    QTabWidget,
    QTextEdit,
    QFileDialog,
    QMessageBox,
    QComboBox,
    QCheckBox,
    QProgressBar,
    QGroupBox,
    QFormLayout,
    QLineEdit,
    QInputDialog,
)
from docx import Document

from src.extractors.pdf_extractor import extract_pdf_text
from src.extractors.docx_extractor import extract_docx_text
from src.extractors.txt_extractor import extract_txt_text
from src.services.openai_client import OpenAIClient
from src.services.summarizer import Summarizer
from src.storage.cache import CacheStore
from src.utils.hashing import hash_text, hash_options
from src.utils.language import detect_language
from src.utils.logger import setup_logger


@dataclass
class FileRecord:
    path: str
    name: str
    size_kb: int
    status: str = "Pendente"
    progress: int = 0
    text: str = ""
    language: str = "desconhecido"
    error: str = ""
    results: Dict[str, str] = field(default_factory=dict)


class WorkerSignals(QObject):
    progress = Signal(str, int)
    finished = Signal(str, dict)
    error = Signal(str, str)
    log = Signal(str)


class SummarizeWorker(QRunnable):
    def __init__(self, record: FileRecord, options: Dict, cache: CacheStore):
        super().__init__()
        self.record = record
        self.options = options
        self.cache = cache
        self.signals = WorkerSignals()

    def run(self):
        try:
            self.signals.log.emit(f"Processando: {self.record.name}")
            self.signals.progress.emit(self.record.path, 10)
            text, error = self._extract_text()
            if error:
                self.signals.log.emit(error)
            if not text.strip():
                if error:
                    raise ValueError(error)
                raise ValueError(
                    "Não foi possível extrair texto útil. Verifique se o arquivo é válido."
                )

            self.signals.progress.emit(self.record.path, 30)
            lang = detect_language(text)
            self.options["detected_language"] = lang

            key = self._cache_key(text)
            cached = self.cache.get(key)
            if cached:
                self.signals.log.emit(f"Cache encontrado para {self.record.name}.")
                self.signals.progress.emit(self.record.path, 100)
                self.signals.finished.emit(self.record.path, cached)
                return

            client = OpenAIClient()
            summarizer = Summarizer(client)
            self.signals.progress.emit(self.record.path, 50)
            results = summarizer.summarize(text, self.options)
            payload = {
                "results": results,
                "language": lang,
            }
            self.cache.set(key, payload)
            self.signals.progress.emit(self.record.path, 100)
            self.signals.finished.emit(self.record.path, payload)
        except Exception as exc:
            self.signals.error.emit(self.record.path, str(exc))

    def _cache_key(self, text: str) -> str:
        text_hash = hash_text(text)
        options_hash = hash_options({
            "model": self.options["model"],
            "tone": self.options["tone"],
            "size": self.options["size"],
            "output_language": self.options["output_language"],
            "keep_english_terms": self.options["keep_english_terms"],
            "reasoning_effort": self.options["reasoning_effort"],
            "high_fidelity": self.options["high_fidelity"],
        })
        return f"{text_hash}_{options_hash}"

    def _extract_text(self):
        ext = os.path.splitext(self.record.path)[1].lower()
        if ext == ".pdf":
            return extract_pdf_text(self.record.path)
        if ext == ".docx":
            return extract_docx_text(self.record.path)
        if ext == ".txt":
            return extract_txt_text(self.record.path)
        return "", "Formato não suportado."


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Resumidor Científico AI")
        self.resize(1200, 720)
        self.setAcceptDrops(True)
        self.thread_pool = QThreadPool()

        self.cache_dir = os.path.expanduser("~/.cache/resumidor_cientifico_ai")
        self.logger = setup_logger(self.cache_dir)
        self.cache = CacheStore(self.cache_dir)

        self.records: Dict[str, FileRecord] = {}

        self._setup_ui()

    def _setup_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        toolbar = QHBoxLayout()
        self.add_button = QPushButton("Adicionar Arquivos")
        self.remove_button = QPushButton("Remover Selecionado")
        self.generate_button = QPushButton("Gerar Resumo")
        self.export_button = QPushButton("Exportar")

        toolbar.addWidget(self.add_button)
        toolbar.addWidget(self.remove_button)
        toolbar.addWidget(self.generate_button)
        toolbar.addWidget(self.export_button)
        toolbar.addStretch()
        layout.addLayout(toolbar)

        content = QHBoxLayout()
        layout.addLayout(content)

        self.file_list = QTreeWidget()
        self.file_list.setHeaderLabels(["Arquivo", "Tamanho (KB)", "Status", "%"])
        self.file_list.setColumnWidth(0, 260)
        self.file_list.setSelectionMode(QTreeWidget.SingleSelection)
        self.file_list.setAcceptDrops(True)
        self.file_list.viewport().setAcceptDrops(True)
        self.file_list.setDragDropMode(QTreeWidget.DropOnly)

        content.addWidget(self.file_list, 1)

        right_panel = QVBoxLayout()
        content.addLayout(right_panel, 2)

        self.tabs = QTabWidget()
        self.tab_summary = QTextEdit()
        self.tab_structured = QTextEdit()
        self.tab_findings = QTextEdit()
        self.tab_limitations = QTextEdit()
        self.tab_keywords = QTextEdit()
        self.tab_questions = QTextEdit()

        for tab in [
            self.tab_summary,
            self.tab_structured,
            self.tab_findings,
            self.tab_limitations,
            self.tab_keywords,
            self.tab_questions,
        ]:
            tab.setReadOnly(True)

        self.tabs.addTab(self.tab_summary, "Resumo")
        self.tabs.addTab(self.tab_structured, "Estruturado")
        self.tabs.addTab(self.tab_findings, "Achados")
        self.tabs.addTab(self.tab_limitations, "Limitações")
        self.tabs.addTab(self.tab_keywords, "Palavras-chave")
        self.tabs.addTab(self.tab_questions, "Perguntas")

        right_panel.addWidget(self.tabs)

        settings_group = QGroupBox("Configurações")
        settings_layout = QFormLayout(settings_group)

        self.model_input = QLineEdit("gpt-5.2")
        self.tone_combo = QComboBox()
        self.tone_combo.addItems(["Didático", "Técnico", "Simplificado"])
        self.size_combo = QComboBox()
        self.size_combo.addItems(["Curto", "Médio", "Longo"])
        self.output_lang_combo = QComboBox()
        self.output_lang_combo.addItems(["PT-BR", "EN"])
        self.reasoning_combo = QComboBox()
        self.reasoning_combo.addItems(["none", "low", "medium", "high", "xhigh"])
        self.reasoning_combo.setCurrentText("medium")
        self.keep_english_terms = QCheckBox("Manter termos técnicos em inglês")
        self.high_fidelity = QCheckBox("Alta fidelidade (mais lento)")

        settings_layout.addRow("Modelo", self.model_input)
        settings_layout.addRow("Tom", self.tone_combo)
        settings_layout.addRow("Tamanho", self.size_combo)
        settings_layout.addRow("Idioma de saída", self.output_lang_combo)
        settings_layout.addRow("Esforço de raciocínio", self.reasoning_combo)
        settings_layout.addRow("", self.keep_english_terms)
        settings_layout.addRow("", self.high_fidelity)

        right_panel.addWidget(settings_group)

        progress_layout = QHBoxLayout()
        self.overall_progress = QProgressBar()
        self.overall_progress.setValue(0)
        progress_layout.addWidget(QLabel("Progresso geral"))
        progress_layout.addWidget(self.overall_progress)
        right_panel.addLayout(progress_layout)

        self.activity_log = QTextEdit()
        self.activity_log.setReadOnly(True)
        right_panel.addWidget(QLabel("Atividade"))
        right_panel.addWidget(self.activity_log)

        self.add_button.clicked.connect(self.add_files)
        self.remove_button.clicked.connect(self.remove_selected)
        self.generate_button.clicked.connect(self.generate_summaries)
        self.export_button.clicked.connect(self.export_results)
        self.file_list.itemSelectionChanged.connect(self.show_selected_result)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        paths = [url.toLocalFile() for url in event.mimeData().urls()]
        self._add_files(paths)

    def add_files(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self,
            "Selecionar arquivos",
            "",
            "Arquivos suportados (*.pdf *.txt *.docx)",
        )
        self._add_files(paths)

    def _add_files(self, paths):
        for path in paths:
            if not path:
                continue
            if path in self.records:
                continue
            name = os.path.basename(path)
            size_kb = math.ceil(os.path.getsize(path) / 1024)
            record = FileRecord(path=path, name=name, size_kb=size_kb)
            self.records[path] = record
            item = QTreeWidgetItem([name, str(size_kb), record.status, str(record.progress)])
            item.setData(0, Qt.UserRole, path)
            self.file_list.addTopLevelItem(item)
        self._log("Arquivos adicionados.")

    def remove_selected(self):
        item = self.file_list.currentItem()
        if not item:
            return
        path = item.data(0, Qt.UserRole)
        self.records.pop(path, None)
        idx = self.file_list.indexOfTopLevelItem(item)
        self.file_list.takeTopLevelItem(idx)
        self._clear_tabs()
        self._log("Arquivo removido.")

    def generate_summaries(self):
        if not self.records:
            QMessageBox.information(self, "Aviso", "Adicione arquivos antes de gerar.")
            return

        options = {
            "model": self.model_input.text().strip() or "gpt-5.2",
            "tone": self.tone_combo.currentText(),
            "size": self.size_combo.currentText(),
            "output_language": self.output_lang_combo.currentText(),
            "keep_english_terms": "Sim" if self.keep_english_terms.isChecked() else "Não",
            "reasoning_effort": self._effective_reasoning_effort(),
            "high_fidelity": self.high_fidelity.isChecked(),
            "review_effort": self._effective_review_effort(),
        }

        self.overall_progress.setValue(0)
        self._log("Iniciando processamento em lote...")

        for record in self.records.values():
            record.status = "Processando"
            record.progress = 0
            self._update_item(record)
            worker = SummarizeWorker(record, options, self.cache)
            worker.signals.progress.connect(self.on_progress)
            worker.signals.finished.connect(self.on_finished)
            worker.signals.error.connect(self.on_error)
            worker.signals.log.connect(self._log)
            self.thread_pool.start(worker)

    def on_progress(self, path: str, value: int):
        record = self.records.get(path)
        if not record:
            return
        record.progress = value
        self._update_item(record)
        self._update_overall_progress()

    def on_finished(self, path: str, payload: dict):
        record = self.records.get(path)
        if not record:
            return
        record.status = "Concluído"
        record.progress = 100
        record.results = payload.get("results", {})
        record.language = payload.get("language", "desconhecido")
        self._update_item(record)
        self._update_overall_progress()
        self._log(f"Concluído: {record.name}")
        self.show_selected_result()

    def on_error(self, path: str, message: str):
        record = self.records.get(path)
        if not record:
            return
        record.status = "Erro"
        record.error = message
        record.progress = 0
        self._update_item(record)
        self._update_overall_progress()
        self._log(f"Erro ao processar {record.name}: {message}")

    def _update_item(self, record: FileRecord):
        for i in range(self.file_list.topLevelItemCount()):
            item = self.file_list.topLevelItem(i)
            if item.data(0, Qt.UserRole) == record.path:
                item.setText(2, record.status)
                item.setText(3, str(record.progress))
                break

    def _update_overall_progress(self):
        if not self.records:
            self.overall_progress.setValue(0)
            return
        total = sum(r.progress for r in self.records.values())
        avg = total // len(self.records)
        self.overall_progress.setValue(avg)

    def show_selected_result(self):
        item = self.file_list.currentItem()
        if not item:
            return
        path = item.data(0, Qt.UserRole)
        record = self.records.get(path)
        if not record or not record.results:
            self._clear_tabs()
            return
        self.tab_summary.setPlainText(record.results.get("Resumo", ""))
        self.tab_structured.setPlainText(record.results.get("Estruturado", ""))
        self.tab_findings.setPlainText(record.results.get("Achados", ""))
        self.tab_limitations.setPlainText(record.results.get("Limitações", ""))
        self.tab_keywords.setPlainText(record.results.get("Palavras-chave", ""))
        self.tab_questions.setPlainText(record.results.get("Perguntas", ""))

    def _clear_tabs(self):
        for tab in [
            self.tab_summary,
            self.tab_structured,
            self.tab_findings,
            self.tab_limitations,
            self.tab_keywords,
            self.tab_questions,
        ]:
            tab.setPlainText("")

    def _effective_reasoning_effort(self) -> str:
        selected = self.reasoning_combo.currentText()
        if self.high_fidelity.isChecked() and selected in {"none", "low", "medium"}:
            return "high"
        return selected

    def _effective_review_effort(self) -> str:
        if self.high_fidelity.isChecked():
            return "xhigh"
        return self.reasoning_combo.currentText()

    def export_results(self):
        if not self.records:
            QMessageBox.information(self, "Aviso", "Não há resultados para exportar.")
            return
        mode, ok = QInputDialog.getItem(
            self,
            "Exportar",
            "Escolha o modo de exportação:",
            ["Um arquivo por artigo", "Arquivo compilado"],
            0,
            False,
        )
        if not ok:
            return

        if mode == "Um arquivo por artigo":
            directory = QFileDialog.getExistingDirectory(
                self, "Escolha a pasta de destino"
            )
            if not directory:
                return
            for record in self.records.values():
                if record.status != "Concluído":
                    continue
                self._export_single(record, directory)
        else:
            path, _ = QFileDialog.getSaveFileName(
                self, "Salvar compilado", "resumos_compilados.md", "Markdown (*.md)"
            )
            if not path:
                return
            content = "\n\n".join(self._format_markdown(r) for r in self.records.values())
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)

        QMessageBox.information(self, "Exportar", "Exportação concluída.")

    def _export_single(self, record: FileRecord, directory: str):
        base = os.path.splitext(record.name)[0]
        md_path = os.path.join(directory, f"{base}.md")
        docx_path = os.path.join(directory, f"{base}.docx")

        with open(md_path, "w", encoding="utf-8") as f:
            f.write(self._format_markdown(record))

        doc = Document()
        doc.add_heading(record.name, level=1)
        for title, key in [
            ("Resumo", "Resumo"),
            ("Resumo estruturado", "Estruturado"),
            ("Principais achados", "Achados"),
            ("Limitações", "Limitações"),
            ("Palavras-chave", "Palavras-chave"),
            ("Perguntas", "Perguntas"),
        ]:
            doc.add_heading(title, level=2)
            doc.add_paragraph(record.results.get(key, ""))
        doc.save(docx_path)

    def _format_markdown(self, record: FileRecord) -> str:
        return (
            f"# {record.name}\n\n"
            f"## Resumo\n{record.results.get('Resumo', '')}\n\n"
            f"## Resumo estruturado\n{record.results.get('Estruturado', '')}\n\n"
            f"## Principais achados\n{record.results.get('Achados', '')}\n\n"
            f"## Limitações\n{record.results.get('Limitações', '')}\n\n"
            f"## Palavras-chave\n{record.results.get('Palavras-chave', '')}\n\n"
            f"## Perguntas\n{record.results.get('Perguntas', '')}\n"
        )

    def _log(self, message: str):
        self.activity_log.append(message)
        self.logger.info(message)
