import { CommonModule } from '@angular/common';
import { Component, OnInit } from '@angular/core';
import { AuthService } from '../../services/auth.service';
import { RegisterService } from '../../services/register.service';

@Component({
  selector: 'app-goal',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './goal.component.html',
  styleUrl: './goal.component.css'
})
export class GoalComponent implements OnInit {
  recommendations: any;
  data: any;
  isLoading = true;
  errorMessage: string | null = null;

  constructor(
    private goalService: RegisterService,
    private authService: AuthService
  ) {}

  ngOnInit(): void {
    // Make sure session is loaded so uid/email are available
    this.authService.loadSession();
    const uid = this.authService.getUid();
    const email = (this.authService as any).getEmail
      ? (this.authService as any).getEmail()
      : null;

    if (!uid && !email) {
      this.errorMessage = 'Sign in to see your personal goals.';
      this.isLoading = false;
      return;
    }

    this.goalService.fetchGoalData({ uid, email: email || '' }).subscribe({
      next: res => {
        // API returns `recommendations` (stringified JSON or object)
        if (res?.recommendations && typeof res.recommendations === 'string') {
          try {
            this.data = JSON.parse(res.recommendations);
          } catch (e) {
            console.error('Failed to parse recommendations JSON', e);
            this.data = res.recommendations;
          }
        } else {
          this.data = res;
        }
        this.isLoading = false;
      },
      error: err => {
        console.error('Failed to load goal data', err);
        this.errorMessage = 'Unable to load your personal goal right now.';
        this.isLoading = false;
      }
    });
  }
}
