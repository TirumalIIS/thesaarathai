import { CommonModule } from '@angular/common';
import { Component, OnInit } from '@angular/core';
import { FormBuilder, FormGroup, ReactiveFormsModule } from '@angular/forms';
import { AuthService } from '../../services/auth.service';
import { RegisterService } from '../../services/register.service';

interface Profile {
  first_name?: string;
  last_name?: string;
  email?: string;
  occupation?: string;
  location?: string;
  dob?: string;
  mobile?: string;
  timezone?: string;
  tone?: string;
  user_id?: string;
  uid?: string;
  goals?: string | string[];
  hobbies?: string | string[];
  interests?: string | string[];
}

@Component({
  selector: 'app-profile',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  templateUrl: './profile.component.html',
  styleUrl: './profile.component.css'
})
export class ProfileComponent implements OnInit {
  profile: Profile | null = null;
  loading = true;
  errorMessage = '';
  uid: string | null = null;

  editMode = false;
  saving = false;
  saveError = '';
  saveSuccess = '';
  profileForm!: FormGroup;
  private saveSuccessTimeoutId: number | null = null;
  readonly timezoneOptions: string[] = [
    'Asia/Kolkata',
    'Europe/London',
    'Europe/Berlin',
    'America/New_York',
    'America/Chicago',
    'America/Denver',
    'America/Los_Angeles',
    'Asia/Dubai',
    'Asia/Singapore',
    'Australia/Sydney'
  ];

  readonly toneOptions: Array<{ value: string; label: string }> = [
    { value: 'casual_friendly', label: 'Casual & Friendly' },
    { value: 'brief_direct', label: 'Brief & Direct' },
    { value: 'encouraging_supportive', label: 'Encouraging & Supportive' },
    { value: 'formal_precise', label: 'Formal & Precise' }
  ];

  constructor(
    private registerService: RegisterService,
    private authService: AuthService,
    private fb: FormBuilder
  ) {}

  ngOnInit(): void {
    this.profileForm = this.fb.group({
      first_name: [''],
      last_name: [''],
      email: [''],
      occupation: [''],
      location: [''],
      dob: [''],
      mobile: [''],
      timezone: [''],
      tone: [''],
      goals: [''],
      hobbies: [''],
      interests: ['']
    });
    this.loadProfile();
  }

  get initials(): string {
    const first = this.profile?.first_name?.trim()?.[0] ?? '';
    const last = this.profile?.last_name?.trim()?.[0] ?? '';
    const letters = `${first}${last}`.toUpperCase();
    return letters || 'U';
  }

  get fullName(): string {
    const parts = [this.profile?.first_name, this.profile?.last_name].filter(Boolean);
    return parts.join(' ') || '';
  }

  get formattedDob(): string | null {
    const dob = this.profile?.dob;
    if (!dob) return null;

    const parsed = new Date(dob);
    if (isNaN(parsed.getTime())) {
      return dob;
    }

    return new Intl.DateTimeFormat('en-US', {
      month: 'long',
      day: 'numeric',
      year: 'numeric'
    }).format(parsed);
  }

  get goalsList(): string[] {
    return this.parseList(this.profile?.goals);
  }

  get hobbiesList(): string[] {
    return this.parseList(this.profile?.hobbies);
  }

  get interestsList(): string[] {
    return this.parseList(this.profile?.interests);
  }

  private loadProfile(): void {
    this.authService.loadSession();
    const uid = this.authService.getUid();
    this.uid = uid;

    if (!uid) {
      this.errorMessage = 'Please log in to view your profile.';
      this.loading = false;
      return;
    }

    this.registerService.getProfile(uid).subscribe({
      next: (data) => {
        this.profile = this.normalizeProfile(data, uid);
        this.resetFormFromProfile();
        this.loading = false;
      },
      error: (error) => {
        this.errorMessage =
          error?.error?.detail ||
          'Unable to load your profile right now. Please try again shortly.';
        this.loading = false;
      }
    });
  }

  startEdit(): void {
    this.saveError = '';
    this.saveSuccess = '';
    this.editMode = true;
    this.resetFormFromProfile();
  }

  cancelEdit(): void {
    this.editMode = false;
    this.saving = false;
    this.saveError = '';
    this.saveSuccess = '';
    this.resetFormFromProfile();
  }

  saveProfile(): void {
    if (!this.uid) {
      this.saveError = 'Please log in again to edit your profile.';
      return;
    }

    this.saveError = '';
    this.saveSuccess = '';
    this.saving = true;

    const formValue = this.profileForm.getRawValue();
    const updates = {
      ...formValue,
      dob: this.normalizeDob(formValue.dob)
    };

    this.registerService.editProfile(this.uid, updates).subscribe({
      next: () => {
        this.saveSuccess = 'Profile updated successfully.';
        if (this.saveSuccessTimeoutId !== null) {
          window.clearTimeout(this.saveSuccessTimeoutId);
        }
        this.saveSuccessTimeoutId = window.setTimeout(() => {
          this.saveSuccess = '';
          this.saveSuccessTimeoutId = null;
        }, 5000);
        this.editMode = false;
        this.saving = false;
        this.loadProfile();
      },
      error: (error) => {
        this.saveError =
          error?.error?.detail ||
          'Unable to update your profile right now. Please try again shortly.';
        this.saving = false;
      }
    });
  }

  private resetFormFromProfile(): void {
    const profile = this.profile;
    if (!profile) return;

    this.profileForm.reset({
      first_name: profile.first_name ?? '',
      last_name: profile.last_name ?? '',
      email: profile.email ?? '',
      occupation: profile.occupation ?? '',
      location: profile.location ?? '',
      dob: this.formatDobForInput(profile.dob) ?? '',
      mobile: profile.mobile ?? '',
      timezone: profile.timezone ?? '',
      tone: profile.tone ?? '',
      goals: this.listToString(profile.goals),
      hobbies: this.listToString(profile.hobbies),
      interests: this.listToString(profile.interests)
    });
  }

  private normalizeProfile(response: any, uid: string): Profile {
    // API may return data directly or nested under user_info
    const root = Array.isArray(response) ? response[0] ?? {} : response ?? {};
    const nested = root.user_info ?? root.user ?? null;
    const merged = nested ? { ...root, ...nested } : { ...root };

    const effectiveUid = merged.uid ?? root.uid ?? uid;

    return {
      ...merged,
      user_id: merged.user_id ?? merged.uid ?? effectiveUid,
      uid: effectiveUid,
      email: merged.email ?? root.email
    };
  }

  private parseList(value: string | string[] | null | undefined): string[] {
    if (Array.isArray(value)) {
      return value.map((item) => `${item}`.trim()).filter(Boolean);
    }

    if (typeof value === 'string') {
      return value
        .split(/,|\n|;/)
        .map((item) => item.trim())
        .filter(Boolean);
    }

    return [];
  }

  private listToString(value: string | string[] | null | undefined): string {
    const list = this.parseList(value);
    return list.join(', ');
  }

  private formatDobForInput(dob: string | null | undefined): string | null {
    if (!dob) return null;
    const parsed = new Date(dob);
    if (isNaN(parsed.getTime())) {
      const short = dob.trim();
      return /^\d{4}-\d{2}-\d{2}$/.test(short) ? short : null;
    }
    const year = parsed.getFullYear();
    const month = `${parsed.getMonth() + 1}`.padStart(2, '0');
    const day = `${parsed.getDate()}`.padStart(2, '0');
    return `${year}-${month}-${day}`;
  }

  private normalizeDob(dob: any): string {
    if (!dob) return '';
    if (typeof dob !== 'string') return `${dob}`;
    return dob.trim();
  }
}
