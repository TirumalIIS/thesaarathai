import { Injectable } from '@angular/core';
import { BehaviorSubject, Observable } from 'rxjs';

export interface UserDetails {
  first_name?: string;
  last_name?: string;
  [key: string]: any;
}

@Injectable({
  providedIn: 'root'
})
export class AuthService {
  private userEmail: string | null = null;
  private uid: string | null = null;

  private readonly emailKey = 'email';
  private readonly uidKey = 'uid';
  private readonly userDetailsKey = 'user_details';

  private userDetailsSubject = new BehaviorSubject<UserDetails | null>(null);
  userDetails$: Observable<UserDetails | null> = this.userDetailsSubject.asObservable();

  // Treat empty/placeholder strings as missing values
  private sanitizeStored(value: string | null): string | null {
    if (!value) return null;
    const trimmed = value.trim();
    if (!trimmed || trimmed === 'null' || trimmed === 'undefined') {
      return null;
    }
    return trimmed;
  }

  private profileKey(id: string): string {
    return `profile_completed_${id}`;
  }

  // Restore any stored session (email, uid, user details)
  loadSession(): void {
    const storedEmail = this.sanitizeStored(localStorage.getItem(this.emailKey));
    const storedUid = this.sanitizeStored(localStorage.getItem(this.uidKey));
    if (storedEmail) {
      this.userEmail = storedEmail;
    } else {
      this.clearUserEmail();
    }
    if (storedUid) {
      this.uid = storedUid;
    } else {
      this.clearUid();
    }

    const storedDetails = localStorage.getItem(this.userDetailsKey);
    if (storedDetails) {
      try {
        this.userDetailsSubject.next(JSON.parse(storedDetails));
      } catch {
        this.userDetailsSubject.next(null);
      }
    }
  }

  setUserEmail(email: string): void {
    this.userEmail = email;
    localStorage.setItem(this.emailKey, email);
  }

  setUid(uid: string): void {
    this.uid = uid;
    localStorage.setItem(this.uidKey, uid);
  }

  setUserSession(email: string, uid: string, details?: UserDetails | null): void {
    this.setUserEmail(email);
    this.setUid(uid);
    if (details && Object.keys(details).length > 0) {
      this.setUserDetails(details);
    } else {
      this.setUserDetails(null);
    }
  }

  getUserEmail(): string | null {
    if (!this.userEmail) {
      const storedEmail = this.sanitizeStored(localStorage.getItem(this.emailKey));
      if (storedEmail) {
        this.userEmail = storedEmail;
      } else {
        this.clearUserEmail();
      }
    }
    return this.userEmail;
  }

  getUid(): string | null {
    if (!this.uid) {
      const storedUid = this.sanitizeStored(localStorage.getItem(this.uidKey));
      if (storedUid) {
        this.uid = storedUid;
      } else {
        this.clearUid();
      }
    }
    return this.uid;
  }

  setUserDetails(details: UserDetails | null): void {
    this.userDetailsSubject.next(details);
    if (details) {
      localStorage.setItem(this.userDetailsKey, JSON.stringify(details));
    } else {
      localStorage.removeItem(this.userDetailsKey);
    }
  }

  clearUserEmail(): void {
    this.userEmail = null;
    localStorage.removeItem(this.emailKey);
  }

  clearUid(): void {
    this.uid = null;
    localStorage.removeItem(this.uidKey);
  }

  markProfileCompleted(id: string): void {
    localStorage.setItem(this.profileKey(id), 'true');
  }

  isProfileCompleted(id: string): boolean {
    return localStorage.getItem(this.profileKey(id)) === 'true';
  }

  isLoggedIn(): boolean {
    return !!this.getUid();
  }

  logout(): void {
    this.clearUserEmail();
    this.clearUid();
    this.setUserDetails(null);
  }
}
