package backoff

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"testing"
	"testing/synctest"
	"time"
)

type experiment struct {
	Work   int64 `json:"work_ms"`
	Notify int64 `json:"notify_ms"`
	Delay  int64 `json:"delay_ms"`
}

func observe(t *testing.T, x experiment) map[string]any {
	if x.Work < 0 || x.Notify < 0 || x.Delay < 0 || x.Work > 900000 || x.Notify > 900000 || x.Delay > 900000 {
		t.Fatal("input outside supported range")
	}
	attempts := 0
	start := time.Now()
	events := []string{}
	transient := errors.New("retryable")
	_, err := Retry(context.Background(), func() (int, error) {
		attempts++
		if attempts == 1 {
			time.Sleep(time.Duration(x.Work) * time.Millisecond)
			events = append(events, "failed")
			return 0, transient
		}
		events = append(events, "retried")
		return 1, nil
	}, WithMaxTries(2), WithBackOff(NewConstantBackOff(time.Duration(x.Delay)*time.Millisecond)), WithNotify(func(e error, d time.Duration) {
		if !errors.Is(e, transient) || d != time.Duration(x.Delay)*time.Millisecond {
			t.Fatal("unexpected notify")
		}
		events = append(events, "notified")
		time.Sleep(time.Duration(x.Notify) * time.Millisecond)
		if time.Since(start)+d > DefaultMaxElapsedTime {
			events = append(events, "over_budget")
		}
	}))
	events = append(events, "returned")
	outcome := "unexpected"
	if err == nil {
		outcome = "success"
	} else if errors.Is(err, ErrMaxElapsedTime) && errors.Is(err, transient) {
		outcome = "budget"
	}
	fmt.Printf("DURATION_MS %d\n", time.Since(start).Milliseconds())
	return map[string]any{"events": events, "observed": map[string]any{"attempts": attempts, "outcome": outcome}}
}
func TestBudgetExperiment(t *testing.T) {
	var cases map[string]experiment
	if err := json.Unmarshal([]byte(os.Getenv("RT_CASES")), &cases); err != nil {
		t.Fatal(err)
	}
	result := map[string]any{}
	for _, k := range []string{"target", "control", "missed"} {
		if x, ok := cases[k]; ok {
			if os.Getenv("RT_WALL") == "explicit" {
				result[k] = observe(t, x)
			} else {
				synctest.Test(t, func(t *testing.T) { result[k] = observe(t, x) })
			}
		}
	}
	raw, err := json.Marshal(result)
	if err != nil {
		t.Fatal(err)
	}
	fmt.Println("RESULT", string(raw))
}
