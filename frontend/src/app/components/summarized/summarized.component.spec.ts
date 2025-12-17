import { ComponentFixture, TestBed } from '@angular/core/testing';

import { SummarizedComponent } from './summarized.component';

describe('SummarizedComponent', () => {
  let component: SummarizedComponent;
  let fixture: ComponentFixture<SummarizedComponent>;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [SummarizedComponent]
    })
    .compileComponents();

    fixture = TestBed.createComponent(SummarizedComponent);
    component = fixture.componentInstance;
    fixture.detectChanges();
  });

  it('should create', () => {
    expect(component).toBeTruthy();
  });
});
