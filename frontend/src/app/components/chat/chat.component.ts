import { Component, OnInit, NgZone } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { CommonModule } from '@angular/common';
import { AuthService } from '../../services/auth.service';
import { RegisterService } from '../../services/register.service';

interface Message {
  text: string;
  sender: string;   // 'You' | 'Saarathi AI'
  timestamp: Date;
  attachments?: ChatAttachment[];
}

interface ChatSession {
  chatId: string;
  title: string;
  date: Date;
}

interface PendingAttachment {
  file: File;
  name: string;
  sizeLabel: string;
  typeLabel: string;
  isImage: boolean;
  previewUrl?: string;
}

interface ChatAttachment {
  name: string;
  sizeLabel: string;
  typeLabel: string;
  isImage: boolean;
  previewUrl?: string;
}

@Component({
  selector: 'app-chat',
  standalone: true,
  imports: [FormsModule, CommonModule],
  templateUrl: './chat.component.html',
  styleUrl: './chat.component.css'
})
export class ChatComponent implements OnInit {
  // messages: Message[] = [
  //   { text: 'Hi there!', sender: 'Saarathi AI', timestamp: new Date() },
  //   { text: 'Hello', sender: 'You', timestamp: new Date() }
  // ];
  // chatHistory: ChatSession[] = [
  //   { title: 'Productivity Tips', date: new Date('2023-10-01') },
  //   { title: 'Goal Setting', date: new Date('2023-10-02') },
  //   { title: 'Time Management', date: new Date('2023-10-03') }
  // ];
  // newMessage: string = '';
  // uid: string | null = null;

  // constructor(private authService: AuthService, private registerService: RegisterService) {}

  // ngOnInit(): void {
  //   this.authService.loadSession();
  //   this.uid = this.authService.getUid();
  // }

  // sendMessage() {
  //   if (this.newMessage.trim()) {
  //     this.messages.push({
  //       text: this.newMessage,
  //       sender: 'You',
  //       timestamp: new Date()
  //     });

  //     // Example placeholder where chat API can be called with uid
  //     const uid = this.uid;
  //     if (uid) {
  //       // Replace this with the actual chat API call once ready:
  //       this.registerService.fetchGoalData(uid).subscribe({
  //         error: (err) => console.error('Chat API call failed', err)
  //       });
  //     }

  //     this.newMessage = '';
  //     // Simulate a response
  //     setTimeout(() => {
  //       this.messages.push({
  //         text: 'That sounds great!',
  //         sender: 'Saarathi AI',
  //         timestamp: new Date()
  //       });
  //     }, 1000);
  //   }
  // }

  // newChat() {
  //   this.messages = [];
  //   this.newMessage = '';
  // }

 messages: Message[] = [];
  chatHistory: ChatSession[] = [];
  historySearch = '';

  newMessage: string = '';
  uid: string | null = null;  // user_id from AuthService
  currentChatId: string | null = null;
  activeChatId: string | null = null;
  startNewChat = false;
  private historyByChatId: Record<string, any[]> = {};

  isSending = false;
  isTranscribing = false;
  isRecording = false;
  isLoadingHistory = false;
  historyError = '';
  transcriptError = '';
  attachmentError = '';
  attachments: PendingAttachment[] = [];
  private mediaRecorder: MediaRecorder | null = null;
  private audioChunks: BlobPart[] = [];

  constructor(
    private authService: AuthService,
    private registerService: RegisterService,
    private ngZone: NgZone
  ) {}

  ngOnInit(): void {
    this.authService.loadSession();
    //  this.uid = 'f6df872f64397e7904d25d0cfd46309bb2781a694b163fd18bf84ab89c7f6da2' 
    //  this.uid='b6daf805b4b632f9bfe4d1e8290c1150bf4ae5b60e60aaa9f657c873e34f3a0d'
    this.uid = this.authService.getUid();   // user_id
    if (this.uid) {
      this.loadHistory(this.uid);
    } else {
      this.historyError = 'Sign in to view your previous chats.';
    }
  }

  sendMessage() {
    const trimmed = this.newMessage.trim();
    if (!trimmed && this.attachments.length === 0) return;

    if (!this.uid) {
      this.messages.push({
        text: 'User session not found. Please login again.',
        sender: 'The Saarathi AI',
        timestamp: new Date()
      });
      return;
    }

    // Push user message to UI
    const userMessage: Message = {
      text: trimmed,
      sender: 'You',
      timestamp: new Date(),
      attachments: this.attachments.map((attachment) => ({
        name: attachment.name,
        sizeLabel: attachment.sizeLabel,
        typeLabel: attachment.typeLabel,
        isImage: attachment.isImage,
        previewUrl: attachment.previewUrl
      }))
    };
    this.messages.push(userMessage);

    this.newMessage = '';
    this.attachmentError = '';
    this.isSending = true;

    const shouldStartNewChat = this.startNewChat || !this.currentChatId;

    if (this.attachments.length > 0) {
      const attachmentTitle = this.getChatTitle(trimmed, this.attachments);
      const historyQuestion = trimmed || attachmentTitle;
      const formData = new FormData();
      this.attachments.forEach((attachment) => {
        formData.append('files', attachment.file, attachment.name);
      });
      if (trimmed) {
        formData.append('question', trimmed);
      }
      if (this.uid) {
        formData.append('user_id', this.uid);
      }
      if (this.currentChatId && !shouldStartNewChat) {
        formData.append('chat_id', this.currentChatId);
      } else {
        formData.append('new_chat', 'true');
      }

      this.registerService.chatWithAttachments(formData).subscribe({
        next: (res) => {
          const answer = this.extractAnswer(res);
          this.messages.push({
            text: answer,
            sender: 'The Saarathi AI',
            timestamp: new Date()
          });
          const chatId = res?.chat_id || this.currentChatId;
          if (chatId) {
            const timestamp = new Date();
            this.appendHistoryItem(chatId, historyQuestion, answer, timestamp);
            this.upsertChatSession(chatId, attachmentTitle, timestamp);
            this.activeChatId = chatId;
            this.currentChatId = chatId;
          }
          this.startNewChat = false;
          this.clearAttachments();
          this.isSending = false;
        },
        error: (err) => {
          console.error('Chat attachment API call failed', err);
          this.messages.push({
            text: 'Sorry, something went wrong while sending attachments.',
            sender: 'The Saarathi AI',
            timestamp: new Date()
          });
          this.isSending = false;
        }
      });
      return;
    }

    this.registerService.chatWithSaarathi(
      this.uid,
      trimmed,
      this.currentChatId,
      shouldStartNewChat
    ).subscribe({
      next: (res) => {
        const answer = this.extractAnswer(res);
        this.messages.push({
          text: answer,
          sender: 'The Saarathi AI',
          timestamp: new Date()
        });
        const chatId = res?.chat_id || this.currentChatId;
        if (chatId) {
          const timestamp = new Date();
          this.appendHistoryItem(chatId, trimmed, answer, timestamp);
          this.upsertChatSession(chatId, trimmed, timestamp);
          this.activeChatId = chatId;
          this.currentChatId = chatId;
        }
        this.startNewChat = false;
        this.isSending = false;
      },
      error: (err) => {
        console.error('Chat API call failed', err);
        this.messages.push({
          text: 'Sorry, something went wrong while contacting Saarathi AI.',
          sender: 'The Saarathi AI',
          timestamp: new Date()
        });
        this.isSending = false;
      }
    });
  }

  private loadHistory(uid: string) {
    this.isLoadingHistory = true;
    this.historyError = '';

    this.registerService.getChatHistory(uid).subscribe({
      next: (history: any) => {
        const rawItems = Array.isArray(history)
          ? history
          : Array.isArray(history?.history)
            ? history.history
            : [];

        const items = rawItems.filter((item: any) => {
          return !this.uid ||
            item?.user_id === this.uid ||
            item?.user_info?.user_id === this.uid;
        });
        items.sort((a: any, b: any) =>
          this.parseDate(a?.created_at || a?.timestamp).getTime() -
          this.parseDate(b?.created_at || b?.timestamp).getTime()
        );

        this.buildChatSessions(items);
        const latestSession = this.chatHistory[0];
        if (latestSession?.chatId) {
          this.activeChatId = latestSession.chatId;
          this.currentChatId = latestSession.chatId;
          this.setMessagesForChat(latestSession.chatId);
          this.startNewChat = false;
        } else {
          this.messages = [];
          this.currentChatId = null;
          this.activeChatId = null;
          this.startNewChat = true;
        }

        this.isLoadingHistory = false;
      },
      error: (err) => {
        console.error('Failed to load chat history', err);
        this.historyError = 'Unable to load your previous chats right now.';
        this.isLoadingHistory = false;
      }
    });
  }

  private buildChatSessions(items: any[]) {
    const grouped: Record<string, any[]> = {};
    items.forEach((item: any) => {
      const chatId = item?.chat_id;
      if (!chatId) return;
      if (!grouped[chatId]) {
        grouped[chatId] = [];
      }
      grouped[chatId].push(item);
    });

    const sessions: ChatSession[] = Object.keys(grouped).map((chatId) => {
      const chatItems = grouped[chatId].slice().sort((a: any, b: any) =>
        this.parseDate(a?.created_at || a?.timestamp).getTime() -
        this.parseDate(b?.created_at || b?.timestamp).getTime()
      );
      const latest = chatItems[0];
      return {
        chatId,
        title: (latest?.question || latest?.title || 'New chat').toString(),
        date: this.parseDate(latest?.created_at || latest?.timestamp)
      };
    });

    sessions.sort((a, b) => b.date.getTime() - a.date.getTime());
    this.historyByChatId = grouped;
    this.chatHistory = sessions;
  }

  private setMessagesForChat(chatId: string) {
    const items = this.historyByChatId[chatId] || [];
    this.messages = items.flatMap((item: any) => {
      const timestamp = this.parseDate(item?.created_at || item?.timestamp);
      const convo: Message[] = [];
      if (item?.question) {
        convo.push({
          text: item.question,
          sender: 'You',
          timestamp
        });
      }
      if (item?.answer) {
        convo.push({
          text: item.answer,
          sender: 'The Saarathi AI',
          timestamp
        });
      }
      return convo;
    });
  }

  private parseDate(value: any): Date {
    const parsed = value ? new Date(value) : new Date();
    return isNaN(parsed.getTime()) ? new Date() : parsed;
  }

  private extractAnswer(res: any): string {
    if (!res) return 'No answer received.';
    if (typeof res === 'string') return res;
    if (res.answer) return res.answer;
    if (res.data?.answer) return res.data.answer;
    if (res.message) return res.message;
    return JSON.stringify(res);
  }

  private getChatTitle(text: string, attachments: PendingAttachment[]): string {
    const trimmed = text.trim();
    if (trimmed) return trimmed;
    if (attachments.length && attachments[0]?.name) return attachments[0].name;
    return 'New chat';
  }

  private upsertChatSession(chatId: string, title: string, date: Date) {
    const existingIndex = this.chatHistory.findIndex((session) => session.chatId === chatId);
    if (existingIndex >= 0) {
      const existing = this.chatHistory[existingIndex];
      const updatedTitle = existing.title === 'New chat' ? title : existing.title;
      const next = [...this.chatHistory];
      next[existingIndex] = { ...existing, title: updatedTitle, date };
      this.chatHistory = next.sort((a, b) => b.date.getTime() - a.date.getTime());
      return;
    }
    this.chatHistory = [
      { chatId, title, date },
      ...this.chatHistory
    ].sort((a, b) => b.date.getTime() - a.date.getTime());
  }

  private appendHistoryItem(chatId: string, question: string, answer: string, timestamp: Date) {
    const nextItem = {
      chat_id: chatId,
      question,
      answer,
      created_at: timestamp.toISOString()
    };
    const existing = this.historyByChatId[chatId] || [];
    this.historyByChatId = {
      ...this.historyByChatId,
      [chatId]: [...existing, nextItem]
    };
  }

  newChat() {
    this.messages = [];
    this.newMessage = '';
    this.currentChatId = null;
    this.activeChatId = null;
    this.startNewChat = true;
  }

  sendQuick(text: string) {
    this.newMessage = text;
    this.sendMessage();
  }

  get filteredChatHistory(): ChatSession[] {
    const term = this.historySearch.trim().toLowerCase();
    if (!term) {
      return this.chatHistory; 
   
    }
    return this.chatHistory.filter((session) =>
      session.title.toLowerCase().includes(term)
    );
  }

  selectChat(session: ChatSession) {
    this.activeChatId = session.chatId;
    this.currentChatId = session.chatId;
    this.startNewChat = false;
    this.newMessage = '';
    this.setMessagesForChat(session.chatId);
    this.clearAttachments();
  }

  onFilesSelected(event: Event) {
    const input = event.target as HTMLInputElement | null;
    const files = input?.files ? Array.from(input.files) : [];
    if (!files.length) return;

    const accepted = files.filter((file) => this.isSupportedAttachment(file));
    const rejectedCount = files.length - accepted.length;

    accepted.forEach((file) => {
      this.attachments.push({
        file,
        name: file.name,
        sizeLabel: this.formatBytes(file.size),
        typeLabel: this.formatTypeLabel(file),
        isImage: file.type.startsWith('image/'),
        previewUrl: file.type.startsWith('image/') ? URL.createObjectURL(file) : undefined
      });
    });

    this.attachmentError = rejectedCount
      ? 'Some files were not supported. Use images, PDFs, DOCX, or TXT files.'
      : '';

    if (input) {
      input.value = '';
    }
  }

  removeAttachment(index: number) {
    const [removed] = this.attachments.splice(index, 1);
    if (removed?.previewUrl) {
      URL.revokeObjectURL(removed.previewUrl);
    }
  }

  clearAttachments() {
    this.attachments.forEach((attachment) => {
      if (attachment.previewUrl) {
        URL.revokeObjectURL(attachment.previewUrl);
      }
    });
    this.attachments = [];
  }

  private isSupportedAttachment(file: File): boolean {
    if (file.type.startsWith('image/')) return true;
    const name = file.name.toLowerCase();
    return (
      file.type === 'application/pdf' ||
      file.type ===
        'application/vnd.openxmlformats-officedocument.wordprocessingml.document' ||
      file.type === 'application/msword' ||
      file.type === 'text/plain' ||
      name.endsWith('.pdf') ||
      name.endsWith('.docx') ||
      name.endsWith('.doc') ||
      name.endsWith('.txt')
    );
  }

  private formatBytes(bytes: number): string {
    if (!bytes) return '0 B';
    const base = 1024;
    const units = ['B', 'KB', 'MB', 'GB'];
    const exponent = Math.min(Math.floor(Math.log(bytes) / Math.log(base)), units.length - 1);
    const value = bytes / Math.pow(base, exponent);
    return `${value.toFixed(value >= 10 || exponent === 0 ? 0 : 1)} ${units[exponent]}`;
  }

  private formatTypeLabel(file: File): string {
    if (file.type.startsWith('image/')) return 'Image';
    const name = file.name.toLowerCase();
    if (name.endsWith('.pdf')) return 'PDF';
    if (name.endsWith('.docx') || name.endsWith('.doc')) return 'DOC';
    if (name.endsWith('.txt')) return 'TXT';
    return 'File';
  }

  toggleRecording() {
    if (this.isRecording) {
      this.stopRecording();
      return;
    }
    this.startRecording();
  }

  private async startRecording() {
    if (!navigator.mediaDevices?.getUserMedia) {
      this.transcriptError = 'Microphone access is not supported in this browser.';
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      this.audioChunks = [];
      this.mediaRecorder = new MediaRecorder(stream);
      this.mediaRecorder.ondataavailable = (event) => {
        if (event.data && event.data.size > 0) {
          this.audioChunks.push(event.data);
        }
      };
      this.mediaRecorder.onstop = () => {
        stream.getTracks().forEach((track) => track.stop());
        this.ngZone.run(() => {
          const audioBlob = new Blob(this.audioChunks, { type: 'audio/webm' });
          this.sendAudioForTranscription(audioBlob);
          this.audioChunks = [];
        });
      };
      this.mediaRecorder.start();
      this.isRecording = true;
      this.transcriptError = '';
    } catch (err) {
      console.error('Microphone access denied', err);
      this.transcriptError = 'Microphone access denied. Please allow it and try again.';
      this.isRecording = false;
    }
  }

  private stopRecording() {
    if (this.mediaRecorder && this.mediaRecorder.state !== 'inactive') {
      this.mediaRecorder.stop();
    }
    this.isRecording = false;
  }

  private sendAudioForTranscription(audioBlob: Blob) {
    const formData = new FormData();
    formData.append('audio', audioBlob, 'recording.webm');
    // formData.append('language', 'en');
    // formData.append('task', 'transcribe');

    this.isTranscribing = true;
    this.transcriptError = '';

    this.registerService.voiceToText(formData).subscribe({
      next: (res) => {
        const text = (res?.text || '').trim();
        if (text) {
          this.newMessage = text;
        } else {
          this.transcriptError = 'No speech detected in the audio.';
        }
        this.isTranscribing = false;
      },
      error: (err) => {
        console.error('Voice to text failed', err);
        this.transcriptError = 'Voice to text failed. Please try again.';
        this.isTranscribing = false;
      }
    });
  }

  isSidebarOpen = true;

  toggleSidebar() {
    this.isSidebarOpen = !this.isSidebarOpen;
  }
}
