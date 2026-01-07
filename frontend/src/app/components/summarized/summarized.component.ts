import { CommonModule } from '@angular/common';
import { Component } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { HttpClient, HttpClientModule, HttpErrorResponse } from '@angular/common/http';
import { RegisterComponent } from '../register/register.component';
import { RegisterService } from '../../services/register.service';

type SummaryBlock =
  | { kind: 'paragraph'; text: string }
  | { kind: 'list'; items: string[] };

type ParsedSummary = {
  blocks: SummaryBlock[];
  bulletsFound: boolean;
};

@Component({
  selector: 'app-summarized',
  standalone: true,
  imports: [CommonModule, FormsModule, HttpClientModule],
  templateUrl: './summarized.component.html',
  styleUrl: './summarized.component.css'
})
export class SummarizedComponent {
  selectedFileName = '';
  selectedFileSize = '';
  hasFile = false;
  selectedFile: File | null = null;

  textInput = '';
  personalize = true;
  uid = '';
  currentMode: 'upload' | 'paste' = 'upload';

  genericSummary = '';
  personaSummary = '';
  genericParsed: ParsedSummary = { blocks: [], bulletsFound: false };
  personaParsed: ParsedSummary = { blocks: [], bulletsFound: false };
  tokenEstimate = '';
  genericOpen = true;
  personaOpen = false;

  loading = false;
  errorMessage = '';
  successMessage = '';

  constructor(private summarizerService: RegisterService) {}

  get textCount(): number {
    return this.textInput.length;
  }

  // Your existing UI logic unchanged...

  onSummarize(): void {
    this.errorMessage = '';
    this.successMessage = '';

    if (!this.selectedFile && !this.textInput.trim()) {
      this.errorMessage = 'Please add a file or paste text to summarize.';
      return;
    }

    const formData = new FormData();
    if (this.selectedFile) formData.append('file', this.selectedFile);
    if (this.textInput.trim()) formData.append('text', this.textInput.trim());
    formData.append('personalize', this.personalize ? 'true' : 'false');
    if (this.uid.trim()) formData.append('uid', this.uid.trim());

    this.loading = true;

    this.summarizerService.summarize(formData).subscribe({
      next: (res) => {
        this.loading = false;
        this.successMessage = 'Summary created successfully.';
        this.genericSummary = res?.summary || res?.summary || '';
        this.personaSummary = res?.personalized_summary || res?.personalized_summary || '';
        this.genericParsed = this.parseSummary(this.genericSummary);
        this.personaParsed = this.parseSummary(this.personaSummary);
        this.tokenEstimate = res?.token_estimate || '';
      },
      error: (err) => {
        this.loading = false;
        this.errorMessage = `Request failed: ${err}`;
      }
    });
  }

  setMode(mode: 'upload' | 'paste'): void {
    this.currentMode = mode;
    if (mode === 'paste') {
      this.clearFile();
    }
  }

  onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input?.files?.[0];
    if (!file) {
      this.clearFile();
      return;
    }

    this.selectedFile = file;
    this.selectedFileName = file.name;
    this.selectedFileSize = this.formatBytes(file.size);
    this.hasFile = true;
    this.errorMessage = '';
  }

  clearFile(): void {
    this.selectedFile = null;
    this.selectedFileName = '';
    this.selectedFileSize = '';
    this.hasFile = false;
  }

  toggleSummary(type: 'generic' | 'persona'): void {
    if (type === 'generic') {
      this.genericOpen = !this.genericOpen;
    } else {
      this.personaOpen = !this.personaOpen;
    }
  }

  private formatBytes(bytes: number): string {
    if (bytes === 0) return '0 B';
    const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(1024));
    const value = bytes / Math.pow(1024, i);
    return `${value.toFixed(value >= 10 ? 0 : 1)}${sizes[i]}`;
  }

  private parseSummary(summary: string): ParsedSummary {
    const normalized = (summary ?? '')
      .replace(/\r\n/g, '\n')
      .replace(/\r/g, '\n')
      .trim();

    if (!normalized) return { blocks: [], bulletsFound: false };

    const blocks: SummaryBlock[] = [];
    let bulletsFound = false;

    let paragraphLines: string[] = [];
    let listItems: string[] = [];

    const flushParagraph = (): void => {
      const text = paragraphLines.join(' ').trim();
      if (text) blocks.push({ kind: 'paragraph', text });
      paragraphLines = [];
    };

    const flushList = (): void => {
      if (listItems.length) blocks.push({ kind: 'list', items: listItems });
      listItems = [];
    };

    for (const rawLine of normalized.split('\n')) {
      const line = rawLine.trim();

      if (!line) {
        flushParagraph();
        flushList();
        continue;
      }

      const bulletMatch = line.match(/^[-*•]\s+(.+)$/);
      if (bulletMatch) {
        bulletsFound = true;
        flushParagraph();
        listItems.push(bulletMatch[1].trim());
        continue;
      }

      flushList();
      paragraphLines.push(line);
    }

    flushParagraph();
    flushList();

    return { blocks, bulletsFound };
  }
}
