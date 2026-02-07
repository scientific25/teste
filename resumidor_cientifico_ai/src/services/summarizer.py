from typing import Dict, List

from src.services.openai_client import OpenAIClient


class Summarizer:
    def __init__(self, client: OpenAIClient):
        self.client = client

    def _chunk_text(self, text: str, max_chars: int = 6000) -> List[str]:
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        chunks = []
        current = []
        current_len = 0

        for p in paragraphs:
            if current_len + len(p) + 2 > max_chars and current:
                chunks.append("\n\n".join(current))
                current = [p]
                current_len = len(p)
            else:
                current.append(p)
                current_len += len(p) + 2

        if current:
            chunks.append("\n\n".join(current))
        return chunks

    def _chunk_prompt(self, chunk: str, options: Dict) -> str:
        return (
            "Você é um assistente científico. Resuma o trecho a seguir de forma fiel e sem inventar dados. "
            "Se algo não estiver no texto, diga 'Não informado no texto fornecido'.\n\n"
            f"Tom: {options['tone']}. Tamanho: {options['size']}. "
            f"Idioma de saída: {options['output_language']}. "
            f"Manter termos técnicos em inglês: {options['keep_english_terms']}.\n\n"
            "Trecho:\n"
            f"{chunk}\n\n"
            "Responda apenas com um resumo conciso do trecho."
        )

    def _final_prompt(self, partials: List[str], options: Dict) -> str:
        merged = "\n\n".join(partials)
        return (
            "Você é um especialista em revisão de artigos. Com base nos resumos parciais abaixo, produza "
            "um resumo consolidado e estruturado. Não invente dados. Quando informações estiverem ausentes, "
            "use 'Não informado no texto fornecido'.\n\n"
            f"Tom: {options['tone']}. Tamanho: {options['size']}. "
            f"Idioma de saída: {options['output_language']}. "
            f"Manter termos técnicos em inglês: {options['keep_english_terms']}.\n\n"
            "Formate a resposta com as seções a seguir, nesta ordem e com títulos claros:\n"
            "1) Resumo curto (5–8 linhas)\n"
            "2) Resumo estruturado (Objetivo, Métodos, Resultados, Conclusão)\n"
            "3) Principais achados (bullets)\n"
            "4) Limitações do estudo\n"
            "5) Palavras-chave sugeridas\n"
            "6) Perguntas para journal club (5 perguntas)\n\n"
            "Resumos parciais:\n"
            f"{merged}"
        )

    def _review_prompt(self, consolidated: str) -> str:
        return (
            "Revise a resposta a seguir para consistência, clareza e fidelidade ao texto. "
            "Não adicione informações novas. Mantenha os títulos e seções.\n\n"
            f"{consolidated}"
        )

    def summarize(self, text: str, options: Dict) -> Dict[str, str]:
        chunks = self._chunk_text(text, max_chars=options.get("max_chars", 6000))
        partials = []
        for chunk in chunks:
            prompt = self._chunk_prompt(chunk, options)
            partials.append(
                self.client.generate(
                    prompt=prompt,
                    model=options["model"],
                    reasoning_effort=options["reasoning_effort"],
                )
            )

        final_prompt = self._final_prompt(partials, options)
        consolidated = self.client.generate(
            prompt=final_prompt,
            model=options["model"],
            reasoning_effort=options["reasoning_effort"],
        )

        if options.get("high_fidelity"):
            consolidated = self.client.generate(
                prompt=self._review_prompt(consolidated),
                model=options["model"],
                reasoning_effort=options.get("review_effort", "high"),
            )

        sections = self._split_sections(consolidated)
        return sections

    def _split_sections(self, text: str) -> Dict[str, str]:
        markers = {
            "Resumo": "Resumo curto",
            "Estruturado": "Resumo estruturado",
            "Achados": "Principais achados",
            "Limitações": "Limitações do estudo",
            "Palavras-chave": "Palavras-chave sugeridas",
            "Perguntas": "Perguntas para journal club",
        }
        results = {key: "" for key in markers}
        current_key = None
        for line in text.splitlines():
            clean = line.strip()
            if not clean:
                continue
            for key, marker in markers.items():
                if marker.lower() in clean.lower():
                    current_key = key
                    results[current_key] = ""
                    break
            else:
                if current_key:
                    results[current_key] += (clean + "\n")
        return {k: v.strip() for k, v in results.items()}
