import { CommonModule } from '@angular/common';
import { Component } from '@angular/core';
import { FormBuilder, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterModule } from '@angular/router';
import { AuthService, UserDetails } from '../../services/auth.service';
import { RegisterService } from '../../services/register.service';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterModule],
  templateUrl: './login.component.html',
  styleUrl: './login.component.css'
})
export class LoginComponent {
  loginForm!: FormGroup;
  submitted = false;
  errorMsg = '';

  constructor(
    private fb: FormBuilder,
    private loginService: RegisterService,
    private authService: AuthService,
    private router: Router
  ) {}

  ngOnInit() {
    this.loginForm = this.fb.group({
      email: ['', [Validators.required, Validators.email]],
      password: ['', Validators.required],
    });
  }

  onSubmit() {
    this.submitted = true;
    if (this.loginForm.valid) {
      this.loginService.loginUser(this.loginForm.value).subscribe(
        (response) => {
          console.log('Login successful', response);
          const { uid, user_info } = response || {};
          const email = this.loginForm.value.email;

          if (uid) {
            this.authService.setUserSession(email, uid, user_info as UserDetails);
          } else {
            console.warn('Login response missing uid');
          }

          window.alert('Login Successful');

          const hasProfile = user_info && Object.keys(user_info).length > 0;
          if (hasProfile) {
            this.router.navigate(['']);
          } else {
            this.router.navigate(['/userdetails']);
          }
        },
        (error) => {
          this.errorMsg = 'Invalid login credentials';
          console.error('Login error', error);
        }
      );
    }
  }
}
