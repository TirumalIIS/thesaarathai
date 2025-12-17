import { Component, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { CommonModule } from '@angular/common';
import { AuthService } from '../../services/auth.service';
import { RegisterService } from '../../services/register.service';

interface Message {
  text: string;
  sender: string;   // 'You' | 'Saarathi AI'
  timestamp: Date;
}

interface ChatSession {
  title: string;
  date: Date;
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

  newMessage: string = '';
  uid: string | null = null;  // user_id from AuthService

  isSending = false;
  isLoadingHistory = false;
  historyError = '';

  constructor(
    private authService: AuthService,
    private registerService: RegisterService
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
    if (!trimmed) return;

    if (!this.uid) {
      this.messages.push({
        text: 'User session not found. Please login again.',
        sender: 'Saarathi AI',
        timestamp: new Date()
      });
      return;
    }

    // Push user message to UI
    const userMessage: Message = {
      text: trimmed,
      sender: 'You',
      timestamp: new Date()
    };
    this.messages.push(userMessage);

    this.newMessage = '';
    this.isSending = true;

    // API call: user_id + question
    this.registerService.chatWithSaarathi(
      this.uid,
      trimmed
    ).subscribe({
      next: (res) => {
        const answer = this.extractAnswer(res);
        this.messages.push({
          text: answer,
          sender: 'Saarathi AI',
          timestamp: new Date()
        });
        this.isSending = false;
      },
      error: (err) => {
        console.error('Chat API call failed', err);
        this.messages.push({
          text: 'Sorry, something went wrong while contacting Saarathi AI.',
          sender: 'Saarathi AI',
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
              sender: 'Saarathi AI',
              timestamp
            });
          }
          return convo;
        });

        this.isLoadingHistory = false;
      },
      error: (err) => {
        console.error('Failed to load chat history', err);
        this.historyError = 'Unable to load your previous chats right now.';
        this.isLoadingHistory = false;
      }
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

  newChat() {
    this.messages = [];
    this.newMessage = '';
  }

  sendQuick(text: string) {
    this.newMessage = text;
    this.sendMessage();
  }
}
