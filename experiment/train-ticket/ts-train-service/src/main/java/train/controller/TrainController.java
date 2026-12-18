package train.controller;

import edu.fudan.common.util.Response;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import train.entity.TrainType;
import train.entity.TrainTypeRequest;
import train.service.TrainService;

import java.util.List;

import static org.springframework.http.ResponseEntity.ok;


@RestController
@RequestMapping("/api/v1/trainservice")
public class TrainController {


    @Autowired
    private TrainService trainService;

    @GetMapping(path = "/trains/welcome")
    public String home(@RequestHeader HttpHeaders headers) {
        return "Welcome to [ Train Service ] !";
    }

    @CrossOrigin(origins = "*")
    @PostMapping(value = "/trains")
    @edu.fudan.common.openapi.DocumentedValidationErrorResponse
    public ResponseEntity<Response<TrainType>> create(@javax.validation.Valid @RequestBody TrainTypeRequest request, @RequestHeader HttpHeaders headers) {
        TrainType trainType = request.toTrainType();
        boolean isCreateSuccess = trainService.create(trainType, headers);
        if (isCreateSuccess) {
            return ok(new Response<TrainType>(1, "create success", null));
        } else {
            return ok(new Response<>(0, "train type already exist", trainType));
        }
    }

    @CrossOrigin(origins = "*")
    @GetMapping(value = "/trains/{id}")
    public ResponseEntity<Response<TrainType>> retrieve(@PathVariable String id, @RequestHeader HttpHeaders headers) {
        TrainType trainType = trainService.retrieve(id, headers);
        if (trainType == null) {
            return ok(new Response<TrainType>(0, "here is no TrainType with the trainType id: " + id, null));
        } else {
            return ok(new Response<>(1, "success", trainType));
        }
    }

    @CrossOrigin(origins = "*")
    @PutMapping(value = "/trains")
    public ResponseEntity<Response<Boolean>> update(@RequestBody TrainType trainType, @RequestHeader HttpHeaders headers) {
        boolean isUpdateSuccess = trainService.update(trainType, headers);
        if (isUpdateSuccess) {
            return ok(new Response<>(1, "update success", isUpdateSuccess));
        } else {
            return ok(new Response<>(0, "there is no trainType with the trainType id", isUpdateSuccess));
        }
    }

    @CrossOrigin(origins = "*")
    @DeleteMapping(value = "/trains/{id}")
    public ResponseEntity<Response<Boolean>> delete(@PathVariable String id, @RequestHeader HttpHeaders headers) {
        boolean isDeleteSuccess = trainService.delete(id, headers);
        if (isDeleteSuccess) {
            return ok(new Response<>(1, "delete success", isDeleteSuccess));
        } else {
            return ok(new Response<Boolean>(0, "there is no train according to id", null));
        }
    }

    @CrossOrigin(origins = "*")
    @GetMapping(value = "/trains")
    public ResponseEntity<Response<List<TrainType>>> query(@RequestHeader HttpHeaders headers) {
        List<TrainType> trainTypes = trainService.query(headers);
        if (trainTypes != null && !trainTypes.isEmpty()) {
            return ok(new Response<>(1, "success", trainTypes));
        } else {
            return ok(new Response<>(0, "no content", trainTypes));
        }
    }
}
