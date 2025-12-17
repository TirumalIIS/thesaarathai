import { Component, OnInit } from '@angular/core';
import { RouterLink, RouterLinkActive } from '@angular/router';
import { RegisterComponent } from '../register/register.component';
import { AuthService } from '../../services/auth.service';
import { Router } from '@angular/router'; 
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-header',
  standalone: true,
  imports: [RouterLink, RouterLinkActive, RegisterComponent, CommonModule],
  templateUrl: './header.component.html',
  styleUrl: './header.component.css'
})
export class HeaderComponent implements OnInit {
 
userName: string = '';
isLoggedIn: boolean = false;

constructor(private authService: AuthService , private router: Router) {}

ngOnInit() {
  // Ensure we hydrate any stored session so the header reflects it immediately
  this.authService.loadSession();
  this.authService.userDetails$.subscribe(details => {
    this.isLoggedIn = this.authService.isLoggedIn();
    const primaryName = [details?.first_name, details?.last_name].filter(Boolean).join(' ').trim();
    const email = this.authService.getUserEmail();
    this.userName = primaryName || (email ? email.split('@')[0] : 'User');
  });
}
logout() {
    this.authService.logout();
    this.router.navigate(['']);  // Navigate to login page after logout
    // this.router.navigate(['/login']);  // Navigate to login page after logout
  }
}
