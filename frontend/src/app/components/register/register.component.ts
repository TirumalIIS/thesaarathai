import { CommonModule } from '@angular/common';
import { Component } from '@angular/core';
import { FormBuilder, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterModule } from '@angular/router';
import { RegisterService } from '../../services/register.service';
import { AuthService } from '../../services/auth.service';


@Component({
  selector: 'app-register',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule,RouterModule],
  templateUrl: './register.component.html',
  styleUrl: './register.component.css'
})
export class RegisterComponent {
registerForm!: FormGroup;
  submitted = false;
  errorMessage = '';

  constructor(
    private fb: FormBuilder,
    private registerService: RegisterService,
    private authService: AuthService,
    private router: Router
  ) {}

  ngOnInit() {
    this.registerForm = this.fb.group({
      fullName: ['', Validators.required],
      email: ['', [Validators.required, Validators.email]],
      password: ['', [Validators.required, Validators.minLength(8)]],
      confirm_Password: ['', Validators.required],
    });
  }

  onSubmit() {
    this.submitted = true;
    this.errorMessage = '';
    if (this.registerForm.valid && this.registerForm.value.password === this.registerForm.value.confirm_Password) {
      this.registerService.registerUser(this.registerForm.value).subscribe({
        next: (response) => {
          console.log('User registered successfully', response);
          const { uid } = response || {};
          const email = this.registerForm.value.email;

          if (uid) {
            this.authService.setUserSession(email, uid);
          } else {
            console.warn('Registration response missing uid; userdetails may redirect.');
            this.authService.setUserEmail(email);
          }

          window.alert('Registration successful. Please log in to continue.');
          this.router.navigate(['/userdetails']);
        },
        error: (error) => {
          console.error('Registration error', error);
          this.errorMessage = 'Registration failed. Please try again.';
        }
      });
    }
  }
}
