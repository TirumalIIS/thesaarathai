import { CommonModule } from '@angular/common';
import { Component, OnInit } from '@angular/core';
import { FormBuilder, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router } from '@angular/router';
import { RegisterService } from '../../services/register.service';
import { AuthService } from '../../services/auth.service';

interface UserDetails {
  first_name: string;
  last_name: string;
  dob: string;
  goals: string;
  hobbies: string;
  interests: string;
  location: string;
  mobile: string;
  occupation: string;
  tone: string;
  timezone:string;

}

@Component({
  selector: 'app-userdetails',
  standalone: true,
  imports: [CommonModule,ReactiveFormsModule],
  templateUrl: './userdetails.component.html',
  styleUrl: './userdetails.component.css'
})
export class UserdetailsComponent implements OnInit {
  userForm: FormGroup;
  apiErrors: any = {};
  uid: string | null = null;
  successMessage = '';

  constructor(
    private fb: FormBuilder,
    private userDetailsService: RegisterService,
    private authService: AuthService,
    private router: Router
  ) {
    this.userForm = this.fb.group({
      first_name: ['', ],
      last_name: ['', ],
      dob: ['', ],
      goals: ['', ],
      hobbies: ['', ],
      interests: ['', ],
      location: ['',],
      mobile: ['',],
      occupation: ['',],
      tone: ['', ],
      timezone:['',]
    });
  }

ngOnInit(): void {
  // Ensure user id is available; redirect to login if missing
  this.authService.loadSession();
  this.uid = this.authService.getUid();
  if (!this.uid) {
    this.apiErrors = { uid: 'Please log in to continue.' };
    this.router.navigate(['/login']);
    return;
  }

  // If profile already completed, skip the form
  if (this.authService.isProfileCompleted(this.uid)) {
    this.router.navigate(['/']);
    return;
  }
}


onSubmit() {
  console.log("11111111111111")
  if (this.userForm.invalid) {
    this.userForm.markAllAsTouched();
    return;
  }
console.log("22222222222222222222")
  this.apiErrors = {};
  this.successMessage = '';

  const payload = this.userForm.getRawValue() as UserDetails;
  

  let uid = this.authService.getUid();
  if (!uid) {
    this.authService.loadSession();
    uid = this.authService.getUid();
  }
  console.log("4444444444444444444")

  if (!uid) {
    console.error('User id not available');
    this.apiErrors = { uid: 'User id missing. Please log in again.' };
    return;
  }

  const finalPayload = { uid, ...payload };

  this.userDetailsService.submitUserDetails(finalPayload).subscribe({
    next: (response) => {
      console.log('login successful');          // Console log
      window.alert('profile updates suceesfully');       // Popup alert
      this.router.navigate(['/login']);           // Navigate to home page
      this.userForm.reset();
    },
    error: (error) => {
       console.log('API error', error.status, error.error);  // <--- important
    if (error.status === 400 && error.error) {
      this.apiErrors = error.error;
    }
    },
  });
}

}
// onSubmit() {
//   if (this.userForm.invalid) {
//     this.userForm.markAllAsTouched();
//     return;
//   }

//   this.apiErrors = {};
//   this.successMessage = '';

//   const payload = this.userForm.getRawValue() as UserDetails;

//   // Get uid dynamically from AuthService or other source
//   let uid = this.authService.getUserEmail();
//   if (!uid) {
//     // Try to rehydrate from storage once more before failing
//     this.authService.loadUserEmail();
//     uid = this.authService.getUserEmail();
//   }

//   if (!uid) {
//     console.error('User email not available');
//     this.apiErrors = { uid: 'User email missing. Please log in again.' };
//     return;
//   }

//   const finalPayload = { uid, ...payload };

//   this.userDetailsService.submitUserDetails(finalPayload).subscribe({
//     next: (response) => {
//       console.log('User details submitted', response);
//       this.successMessage = 'Profile updated successfully';
//       this.userForm.reset();
//     },
//     error: (error) => {
//       if (error.status === 400 && error.error) {
//         this.apiErrors = error.error;
//       }
//     },
//   });
//   // onSubmit() {
//   //   console.log("llllllllllllllllllllllllllll")
//   //   if (this.userForm.invalid) {
//   //     this.userForm.markAllAsTouched();
//   //     return;
      
//   //   }
//   //   console.log("ppppppppppppppppppppp")

//   //   this.apiErrors = {};

//   //   const payload = this.userForm.getRawValue() as UserDetails;
//   //    console.log("rrrrrrrrrrrrrrrrr")
//   //   this.userDetailsService.submitUserDetails(payload).subscribe({
//   //     next: (response) => {
//   //       console.log('User details submitted', response);
//   //       // Handle success, e.g., notify user or reset form
//   //     },
//   //     error: (error) => {
//   //       if (error.status === 400 && error.error) {
//   //         this.apiErrors = error.error;
//   //       }
//   //     },
//   //   });
//   // }
// } 


// onSubmit() {
//   if (this.userForm.invalid) {
//     this.userForm.markAllAsTouched();
//     return;
//   }

//   this.apiErrors = {};
//   this.successMessage = '';

//   const payload = this.userForm.getRawValue() as UserDetails;

//   let uid = this.authService.getUserEmail();
//   if (!uid) {
//     this.authService.loadUserEmail();
//     uid = this.authService.getUserEmail();
//   }

//   if (!uid) {
//     console.error('User email not available');
//     this.apiErrors = { uid: 'User email missing. Please log in again.' };
//     return;
//   }

//   const finalPayload = { uid, ...payload };

//   this.userDetailsService.submitUserDetails(finalPayload).subscribe({
//     next: (response) => {
//       console.log('login successful');          // Console log
//       window.alert('Login successfully');       // Popup alert
//       this.authService.markProfileCompleted(uid as string);
//       this.router.navigate(['/']);           // Navigate to home page
//       this.userForm.reset();
//     },
//     error: (error) => {
//       if (error.status === 400 && error.error) {
//         this.apiErrors = error.error;
//       }
//     },
//   });
// }
